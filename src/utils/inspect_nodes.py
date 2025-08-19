from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'Tek@1402Ppkwy'))

with driver.session() as session:
    print('='*70)
    print('COMPLETE DOCUMENT NODE LIST (44 total)')
    print('='*70)
    
    # Get all documents with details
    result = session.run('''
        MATCH (d:Document)
        OPTIONAL MATCH (d)-[:MENTIONS]->(e:Entity)
        WITH d, count(e) as entity_count
        RETURN d.id as id,
               d.source as source,
               substring(d.content, 0, 100) as preview,
               entity_count
        ORDER BY d.source, d.created_at
    ''')
    
    docs = list(result)
    current_source = None
    
    for i, doc in enumerate(docs, 1):
        if doc['source'] != current_source:
            current_source = doc['source']
            print(f'\n--- Source: {current_source} ---')
        
        print(f'\nDoc {i}: ID={doc["id"][:15]}...')
        print(f'  Entities mentioned: {doc["entity_count"]}')
        print(f'  Content: {doc["preview"][:80]}...')
    
    print('\n' + '='*70)
    print('ENTITY-DOCUMENT CONNECTIONS')
    print('='*70)
    
    result = session.run('''
        MATCH (e:Entity)<-[:MENTIONS]-(d:Document)
        WITH e, count(d) as doc_count
        ORDER BY doc_count DESC
        RETURN e.name as name, e.type as type, doc_count
    ''')
    
    for record in result:
        print(f'{record["type"] or "Unknown":10} | {record["name"]:30} | Mentioned in {record["doc_count"]} documents')

driver.close()