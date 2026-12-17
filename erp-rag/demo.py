"""Offline purchase order QA. All policies and orders are fictional."""
import argparse
import json
from time import perf_counter
from statistics import median
from sklearn.feature_extraction.text import TfidfVectorizer

DOCS = {
    "采购制度": """超过 5 万元的采购订单需要财务总监审批。
采购订单变更供应商后，需重新提交审批。

采购订单收货后 3 个工作日内完成验收。
验收不合格时，采购员需在系统发起退货。""",
    "付款制度": """付款前必须核对采购订单、收货单和发票。
发票金额与订单不符时暂停付款并通知财务。

预付款比例最高为合同金额的 30%。
预付款必须附供应商盖章的合同。""",
    "订单样例": """PO-101 的供应商是青禾办公。
PO-101 的含税金额为 62000 元。

PO-102 的供应商是云帆文具。
PO-102 的含税金额为 28000 元。"""
}
# Keep policy paragraphs intact. IDs identify the cited paragraph.
chunks = {f"{doc}-{i}": p for doc, body in DOCS.items()
          for i, p in enumerate(body.split("\n\n"), 1)}
ids = list(chunks)
vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 4))
index = vectorizer.fit_transform(chunks.values())
threshold = 0.16

def generate(question, hits, model):
    """Optional local Ollama generation over retrieved evidence only."""
    from urllib.request import Request, urlopen
    evidence = {key: chunks[key] for key in hits}
    prompt = ("仅依据下列资料回答。缺少依据时回答资料不足，source 为 null。"
              "返回 JSON，answer 为简洁中文答案，source 为支持答案的一个原始段落编号。"
              + json.dumps(dict(question=question, evidence=evidence), ensure_ascii=False))
    payload = dict(model=model, prompt=prompt, stream=False, format="json",
                   options={"temperature": 0})
    req = Request("http://127.0.0.1:11434/api/generate",
                  data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        answer = json.loads(json.load(response)["response"])
    if answer.get("source") not in hits or not answer.get("answer"):
        return dict(answer="资料不足", source=None, hits=hits)
    return dict(answer=answer["answer"], source=answer["source"], hits=hits)


def ask(question, k=2, model=None):
    q = vectorizer.transform([question])
    scores = (index @ q.T).toarray().ravel()
    hits = [ids[i] for i in scores.argsort()[::-1][:k] if scores[i] >= threshold]
    if model and hits:
        return generate(question, hits, model)
    # Extract the most relevant sentence from retrieved paragraphs.
    candidates = [(key, s) for key in hits for s in chunks[key].splitlines()]
    if not candidates:
        return dict(answer="资料不足", source=None, hits=hits)
    sim = (vectorizer.transform([s for _, s in candidates]) @ q.T).toarray().ravel()
    key, sentence = candidates[sim.argmax()]
    return dict(answer=sentence, source=key, hits=hits)

tests = [
    ("超过 5 万元的采购订单谁审批？", "采购制度-1", "财务总监"),
    ("变更供应商之后怎么办？", "采购制度-1", "重新提交审批"),
    ("收货后多久完成验收？", "采购制度-2", "3 个工作日"),
    ("验收不合格怎么办？", "采购制度-2", "发起退货"),
    ("付款前必须核对哪些单据？", "付款制度-1", "收货单"),
    ("发票金额与订单不符怎么办？", "付款制度-1", "暂停付款"),
    ("预付款比例最高是多少？", "付款制度-2", "30%"),
    ("PO-101 的供应商是谁？", "订单样例-1", "青禾办公"),
    ("PO-102 的含税金额是多少？", "订单样例-2", "28000"),
    ("谁负责签字放行大额订单？", "采购制度-1", "财务总监"),
    ("员工有几天年假？", None, "资料不足"),
    ("采购订单的保修期限是多久？", None, "资料不足"),
]

def evaluate(k, model=None):
    rows, times = [], []
    for question, gold, target in tests:
        start = perf_counter()
        result = ask(question, k, model)
        times.append((perf_counter() - start) * 1000)
        rows.append(dict(question=question, expected=gold, target=target, **result,
                         hit=gold in result['hits'] if gold else None,
                         passed=result['source'] == gold and target in result['answer']))
    known = [r for r in rows if r['expected']]
    unknown = [r for r in rows if not r['expected']]
    return dict(k=k, hit_rate=sum(r['hit'] for r in known)/len(known),
                answer_pass=sum(r['passed'] for r in known)/len(known),
                refusal_pass=sum(r['passed'] for r in unknown)/len(unknown),
                p50_ms=median(times), p95_ms=sorted(times)[-1],
                api_cost_usd=0, cases=rows)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?")
    parser.add_argument("--k", type=int, choices=range(1, len(ids)+1), default=2)
    parser.add_argument("--model", help="Installed local Ollama model name")
    args = parser.parse_args()
    print(json.dumps(ask(args.question, args.k, args.model) if args.question else evaluate(args.k, args.model),
                     ensure_ascii=False, indent=2))
