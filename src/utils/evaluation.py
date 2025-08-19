"""
TruLens Evaluation Module
Provides evaluation metrics and testing for the RAG system
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import asyncio

from dotenv import load_dotenv
import pandas as pd
import numpy as np

from trulens_eval import Tru, Feedback, TruLlama, LiteLLM
from trulens_eval.feedback import Groundedness
from trulens_eval.feedback.provider import OpenAI as TruLensOpenAI
from trulens_eval.app import App
from trulens_eval.schema import Select

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.chains import RetrievalQA
from langchain_community.vectorstores import Chroma
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class RAGEvaluator:
    """Evaluator for RAG system using TruLens"""
    
    def __init__(self):
        """Initialize the evaluator"""
        # Initialize TruLens
        self.tru = Tru(database_url=os.getenv("TRULENS_DATABASE_URL", "sqlite:///./trulens.db"))
        
        # Initialize OpenAI provider for evaluation
        self.openai_provider = TruLensOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        # Initialize feedback functions
        self.setup_feedback_functions()
        
        # Test data storage
        self.test_results = []
        
        logger.info("RAG Evaluator initialized")
    
    def setup_feedback_functions(self):
        """Setup TruLens feedback functions"""
        # Answer relevance - how relevant is the answer to the question
        self.f_answer_relevance = Feedback(
            self.openai_provider.relevance,
            name="Answer Relevance"
        ).on_input_output()
        
        # Context relevance - how relevant is the retrieved context to the question
        self.f_context_relevance = Feedback(
            self.openai_provider.relevance,
            name="Context Relevance"
        ).on_input().on(Select.RecordCalls.retrieve.rets[:])
        
        # Groundedness - is the answer grounded in the retrieved context
        grounded = Groundedness(groundedness_provider=self.openai_provider)
        self.f_groundedness = Feedback(
            grounded.groundedness_measure,
            name="Groundedness"
        ).on(Select.RecordCalls.retrieve.rets[:]).on_output()
        
        # Completeness - does the answer fully address the question
        self.f_completeness = Feedback(
            self.openai_provider.completeness,
            name="Answer Completeness"
        ).on_input_output()
        
        # Coherence - is the answer coherent and well-structured
        self.f_coherence = Feedback(
            self.openai_provider.coherence,
            name="Answer Coherence"
        ).on_output()
        
        logger.info("Feedback functions configured")
    
    def create_test_cases(self) -> List[Dict]:
        """Create comprehensive test cases for evaluation"""
        test_cases = [
            # Factual Questions
            {
                "category": "Factual",
                "query": "What is the Battle of Waterloo?",
                "expected_concepts": ["Napoleon", "1815", "Wellington", "defeat"],
                "min_relevance": 0.8
            },
            {
                "category": "Factual",
                "query": "Who was Napoleon Bonaparte?",
                "expected_concepts": ["French", "Emperor", "military", "leader"],
                "min_relevance": 0.8
            },
            
            # Relationship Questions
            {
                "category": "Relationship",
                "query": "What was the relationship between Napoleon and Talleyrand?",
                "expected_concepts": ["diplomat", "foreign minister", "advisor"],
                "min_relevance": 0.7
            },
            
            # Complex Queries
            {
                "category": "Complex",
                "query": "Explain the causes and consequences of the Battle of Waterloo",
                "expected_concepts": ["causes", "consequences", "Europe", "exile"],
                "min_relevance": 0.75
            },
            
            # Comparative Questions
            {
                "category": "Comparative",
                "query": "Compare Napoleon's military strategies with modern warfare",
                "expected_concepts": ["strategy", "tactics", "comparison"],
                "min_relevance": 0.7
            },
            
            # Timeline Questions
            {
                "category": "Timeline",
                "query": "What were the key events in Napoleon's life from 1800 to 1815?",
                "expected_concepts": ["chronology", "events", "dates"],
                "min_relevance": 0.75
            },
            
            # Contextual Questions
            {
                "category": "Contextual",
                "query": "How did the Battle of Waterloo impact European politics?",
                "expected_concepts": ["impact", "Europe", "politics", "aftermath"],
                "min_relevance": 0.75
            },
            
            # Entity Extraction
            {
                "category": "Entity",
                "query": "List all the important people mentioned in relation to Napoleon",
                "expected_concepts": ["people", "names", "relationships"],
                "min_relevance": 0.7
            },
            
            # Analytical Questions
            {
                "category": "Analytical",
                "query": "Analyze the factors that led to Napoleon's downfall",
                "expected_concepts": ["factors", "analysis", "downfall", "reasons"],
                "min_relevance": 0.75
            },
            
            # Hypothetical Questions
            {
                "category": "Hypothetical",
                "query": "What might have happened if Napoleon won at Waterloo?",
                "expected_concepts": ["hypothetical", "alternative", "outcome"],
                "min_relevance": 0.65
            }
        ]
        
        return test_cases
    
    async def evaluate_query(self, query: str, expected_concepts: List[str] = None) -> Dict:
        """Evaluate a single query"""
        try:
            # Make API call to query endpoint
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"http://localhost:{os.getenv('QUERY_API_PORT', 5001)}/api/query",
                    json={"query": query}
                ) as response:
                    result = await response.json()
            
            if not result.get("success"):
                return {
                    "query": query,
                    "success": False,
                    "error": result.get("error", "Query failed")
                }
            
            response_text = result.get("response", "")
            
            # Calculate metrics
            metrics = {
                "query": query,
                "response": response_text,
                "response_length": len(response_text),
                "memories_used": result.get("memories_used", 0),
                "knowledge_used": result.get("knowledge_used", 0),
                "timestamp": datetime.now().isoformat()
            }
            
            # Check for expected concepts
            if expected_concepts:
                found_concepts = []
                for concept in expected_concepts:
                    if concept.lower() in response_text.lower():
                        found_concepts.append(concept)
                
                metrics["concept_coverage"] = len(found_concepts) / len(expected_concepts)
                metrics["found_concepts"] = found_concepts
                metrics["missing_concepts"] = [c for c in expected_concepts if c not in found_concepts]
            
            # Calculate simple relevance score (would use TruLens in production)
            if expected_concepts:
                metrics["relevance_score"] = metrics["concept_coverage"]
            else:
                metrics["relevance_score"] = 0.5  # Default
            
            metrics["success"] = True
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error evaluating query: {e}")
            return {
                "query": query,
                "success": False,
                "error": str(e)
            }
    
    async def run_evaluation_suite(self) -> pd.DataFrame:
        """Run complete evaluation suite"""
        logger.info("Starting evaluation suite")
        
        test_cases = self.create_test_cases()
        results = []
        
        for test_case in test_cases:
            logger.info(f"Evaluating: {test_case['query']}")
            
            result = await self.evaluate_query(
                test_case["query"],
                test_case.get("expected_concepts")
            )
            
            result["category"] = test_case["category"]
            result["min_relevance"] = test_case.get("min_relevance", 0.7)
            result["passed"] = result.get("relevance_score", 0) >= test_case.get("min_relevance", 0.7)
            
            results.append(result)
            
            # Small delay to avoid overwhelming the API
            await asyncio.sleep(1)
        
        # Convert to DataFrame
        df = pd.DataFrame(results)
        
        # Calculate aggregate metrics
        summary = {
            "total_tests": len(results),
            "successful_queries": df["success"].sum(),
            "passed_tests": df["passed"].sum() if "passed" in df else 0,
            "avg_relevance": df["relevance_score"].mean() if "relevance_score" in df else 0,
            "avg_response_length": df["response_length"].mean() if "response_length" in df else 0,
            "avg_knowledge_used": df["knowledge_used"].mean() if "knowledge_used" in df else 0,
            "categories_tested": df["category"].unique().tolist() if "category" in df else []
        }
        
        logger.info(f"Evaluation complete. Summary: {summary}")
        
        # Save results
        df.to_csv("evaluation_results.csv", index=False)
        
        with open("evaluation_summary.json", "w") as f:
            json.dump(summary, f, indent=2)
        
        return df
    
    def analyze_results(self, df: pd.DataFrame) -> Dict:
        """Analyze evaluation results"""
        analysis = {}
        
        # Overall performance
        analysis["overall"] = {
            "success_rate": df["success"].mean() * 100,
            "pass_rate": df["passed"].mean() * 100 if "passed" in df else 0,
            "avg_relevance": df["relevance_score"].mean() if "relevance_score" in df else 0
        }
        
        # Performance by category
        if "category" in df:
            category_perf = df.groupby("category").agg({
                "success": "mean",
                "passed": "mean",
                "relevance_score": "mean",
                "response_length": "mean"
            }).to_dict()
            analysis["by_category"] = category_perf
        
        # Identify weak areas
        if "passed" in df:
            failed_tests = df[~df["passed"]]
            if not failed_tests.empty:
                analysis["weak_areas"] = {
                    "failed_queries": failed_tests["query"].tolist(),
                    "categories": failed_tests["category"].unique().tolist() if "category" in failed_tests else []
                }
        
        # Resource usage
        analysis["resource_usage"] = {
            "avg_memories": df["memories_used"].mean() if "memories_used" in df else 0,
            "avg_knowledge": df["knowledge_used"].mean() if "knowledge_used" in df else 0,
            "total_memories": df["memories_used"].sum() if "memories_used" in df else 0,
            "total_knowledge": df["knowledge_used"].sum() if "knowledge_used" in df else 0
        }
        
        return analysis
    
    def generate_report(self, df: pd.DataFrame, analysis: Dict) -> str:
        """Generate evaluation report"""
        report = []
        report.append("=" * 60)
        report.append("RAG SYSTEM EVALUATION REPORT")
        report.append("=" * 60)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Overall Performance
        report.append("OVERALL PERFORMANCE")
        report.append("-" * 30)
        report.append(f"Success Rate: {analysis['overall']['success_rate']:.1f}%")
        report.append(f"Pass Rate: {analysis['overall']['pass_rate']:.1f}%")
        report.append(f"Average Relevance: {analysis['overall']['avg_relevance']:.2f}")
        report.append("")
        
        # Category Performance
        if "by_category" in analysis:
            report.append("PERFORMANCE BY CATEGORY")
            report.append("-" * 30)
            for category in analysis["by_category"].get("success", {}):
                success = analysis["by_category"]["success"][category] * 100
                relevance = analysis["by_category"]["relevance_score"].get(category, 0)
                report.append(f"{category:15} Success: {success:5.1f}%  Relevance: {relevance:.2f}")
            report.append("")
        
        # Resource Usage
        report.append("RESOURCE USAGE")
        report.append("-" * 30)
        report.append(f"Avg Memories Used: {analysis['resource_usage']['avg_memories']:.1f}")
        report.append(f"Avg Knowledge Used: {analysis['resource_usage']['avg_knowledge']:.1f}")
        report.append("")
        
        # Weak Areas
        if "weak_areas" in analysis:
            report.append("AREAS FOR IMPROVEMENT")
            report.append("-" * 30)
            report.append(f"Failed Tests: {len(analysis['weak_areas']['failed_queries'])}")
            for query in analysis['weak_areas']['failed_queries'][:5]:
                report.append(f"  - {query}")
            report.append("")
        
        # Recommendations
        report.append("RECOMMENDATIONS")
        report.append("-" * 30)
        
        if analysis['overall']['avg_relevance'] < 0.7:
            report.append("- Consider improving context retrieval mechanisms")
        
        if analysis['overall']['pass_rate'] < 70:
            report.append("- Review and enhance knowledge base content")
        
        if analysis['resource_usage']['avg_knowledge'] < 2:
            report.append("- Knowledge base may be underutilized")
        
        report.append("")
        report.append("=" * 60)
        
        report_text = "\n".join(report)
        
        # Save report
        with open("evaluation_report.txt", "w") as f:
            f.write(report_text)
        
        return report_text

async def main():
    """Main evaluation function"""
    evaluator = RAGEvaluator()
    
    # Run evaluation suite
    results_df = await evaluator.run_evaluation_suite()
    
    # Analyze results
    analysis = evaluator.analyze_results(results_df)
    
    # Generate report
    report = evaluator.generate_report(results_df, analysis)
    
    print(report)
    
    return results_df, analysis

if __name__ == "__main__":
    asyncio.run(main())