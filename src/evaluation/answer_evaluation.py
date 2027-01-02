import time
import uuid

from src.graph.agent_graph import graph

tests = [
    {"question": "When is salary paid?", "expected": "last working day"},
    {"question": "How many sick leaves do I get in a year?", "expected": "10"},
    {"question": "How many days a week can I work from home?", "expected": "two"},
    {"question": "What is the price of the Ergonomic Chair?", "expected": "18500"},
    {"question": "In which city was Sunrise Software founded?", "expected": "pune"},
    {"question": "What is the company policy on bringing pets to office?", "expected": "hr@sunrise.example"},

    # tough questions
    {"question": "I am a manager and I want to resign today. After how many days can I leave?", "expected": "90"},
    {"question": "mujhe kaam se bengaluru jana he, hotel ka ek raat ka kitna milega?", "expected": "7500"},
    {"question": "What is the total cost of 3 Ergonomic Chairs and 2 Wireless Keyboards?", "expected": "59298"},
    {"question": "We get 5 work from home days a week, right?", "expected": "two"},
    {"question": "My office laptop was stolen last night. How fast must I report it?", "expected": "one hour"},
    {"question": "A supplier gave me a watch worth 5000 rupees. Can I keep it?", "expected": "decline"},
    {"question": "I joined last month. Can I work from home tomorrow?", "expected": "three months"},
    {"question": "What is the salary of the CEO?", "expected": "hr@sunrise.example"},

    # can fail: search returns 5 chunks, so the bot may not see the whole price list
    {"question": "Which is the most expensive product in the whole price list?", "expected": "145000"},
]

passed = 0

for test in tests:
    # new thread every time, so old chats do not help the bot
    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 10}
    start = {"messages": [{"role": "user", "content": test["question"]}]}
    result = graph.invoke(start, config)
    answer = result["messages"][-1].text

    # 18,500 and 18500 should both match, and **bold** should not matter
    clean = answer.lower().replace(",", "").replace("*", "")

    if test["expected"] in clean:
        passed = passed + 1
        print("PASS", test["question"])
    else:
        print("FAIL", test["question"])
        print("   expected:", test["expected"])
        print("   got:", answer)

    # Gemini free tier allows only a few calls per minute
    time.sleep(6)

print(f"\n{passed} / {len(tests)} passed")