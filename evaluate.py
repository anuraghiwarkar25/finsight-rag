from rag import ask, client

TESTS = [
    ("What was Apple's total revenue in 2024?", ["391,035", "391.0"]),
    ("What was Apple's net income in 2024?", ["93,736", "93.7"]),
    ("What were Apple's total assets in 2024?", ["364,980", "364.9", "365.0"]),
    ("What was Tesla's total revenue in 2024?", ["97,690", "97.69", "97.7"]),
    ("How much did Tesla spend on research and development in 2024?", ["4,540", "4.54"]),
    ("Why did Tesla's R&D expenses increase in 2024?", ["AI programs"]),
    ("What was Microsoft's total revenue in 2024?", ["245,122", "245.1"]),
    ("What was Microsoft's net income in 2024?", ["88,136", "88.1"]),
    ("How many cars did Apple sell in 2024?", ["don't know"]),
    ("What was the total revenue in 2024?", ["Which company"]),
    ("How much did Apple spend on research and development in 2024?", ["31,370", "31.37", "31.4"]),
    ("What were Tesla's total assets in 2024?", ["122,070", "122.07", "122.1"]),
    ("What was Microsoft's operating income in 2024?", ["109,433", "109.4"]),
]

passed = 0
for question, expected in TESTS:
    answer = ask(question)
    ok = any(word.lower() in answer.lower() for word in expected)
    if ok:
        passed += 1
        print("PASS", question)
    else:
        print("FAIL", question)
        print("     Expected:", expected[0])
        print("     Got:", answer)

print(f"\nScore: {passed}/{len(TESTS)}")
client.close()