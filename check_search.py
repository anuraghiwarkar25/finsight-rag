from rag import search, client

CHECKS = [
    ("How much did Tesla spend on research and development in 2024?", "Tesla", "4,540"),
    ("What was Microsoft's net income in 2024?", "Microsoft", "88,136"),
]

for question, company, number in CHECKS:
    print(question)
    for hit in search(question, [company]):
        found = number in hit.payload["text"]
        print("   Page", hit.payload["page"], "- sahi number hai?", found)

client.close()