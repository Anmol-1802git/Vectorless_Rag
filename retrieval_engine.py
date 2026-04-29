"""
retrieval_engine.py – VectorLess retrieval using BM25 + keyword scoring.
No embeddings, no vector DB. Pure text matching.
"""
import re, math
from collections import Counter
from knowledge_tree import build_tree, get_all_nodes

STOPWORDS = {
    "a","an","the","is","are","was","were","be","been","being","have","has",
    "had","do","does","did","will","would","could","should","may","might",
    "shall","can","need","dare","ought","used","to","of","in","for","on",
    "with","at","by","from","up","about","into","through","during","before",
    "after","above","below","between","out","off","over","under","again",
    "further","then","once","and","but","or","nor","so","yet","both","either",
    "neither","not","only","own","same","than","too","very","just","because",
    "as","until","while","although","though","since","unless","if","when",
    "where","which","who","whom","this","that","these","those","it","its",
    "they","them","their","what","how","all","each","every","both","few",
    "more","most","other","some","such","no","any","i","we","you","he","she"
}

K1, B = 1.5, 0.75   # BM25 parameters

def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 2]

class VectorlessEngine:
    def __init__(self):
        self.tree  = build_tree()
        self.nodes = get_all_nodes(self.tree)
        self._build_index()

    def _build_index(self):
        self.corpus_tokens = []
        for node in self.nodes:
            combined = node["title"] + " " + node["content"]
            self.corpus_tokens.append(tokenize(combined))

        N = len(self.corpus_tokens)
        avg_dl = sum(len(t) for t in self.corpus_tokens) / max(N, 1)

        # IDF
        df = Counter()
        for tokens in self.corpus_tokens:
            for t in set(tokens):
                df[t] += 1
        self.idf = {t: math.log((N - f + 0.5) / (f + 0.5) + 1)
                    for t, f in df.items()}
        self.avg_dl = avg_dl

    def _bm25_score(self, query_tokens: list[str], doc_idx: int) -> float:
        doc_tokens = self.corpus_tokens[doc_idx]
        dl = len(doc_tokens)
        tf_map = Counter(doc_tokens)
        score = 0.0
        for qt in query_tokens:
            if qt not in self.idf:
                continue
            tf = tf_map.get(qt, 0)
            num = tf * (K1 + 1)
            den = tf + K1 * (1 - B + B * dl / max(self.avg_dl, 1))
            score += self.idf[qt] * (num / den)
        return score

    def _title_boost(self, query_tokens: list[str], node: dict) -> float:
        title_tokens = set(tokenize(node["title"]))
        overlap = sum(1 for qt in query_tokens if qt in title_tokens)
        return overlap * 2.0

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        scored = []
        for i, node in enumerate(self.nodes):
            score = self._bm25_score(q_tokens, i) + self._title_boost(q_tokens, node)
            if score > 0:
                scored.append((score, i))

        scored.sort(reverse=True)
        results = []
        for score, idx in scored[:top_k]:
            node = self.nodes[idx]
            snippet = self._make_snippet(node["content"], q_tokens)
            results.append({
                "id":      node["id"],
                "path":    node["path"],
                "title":   node["title"],
                "level":   node["level"],
                "score":   round(score, 3),
                "snippet": snippet,
                "content": node["content"]
            })
        return results

    def _make_snippet(self, content: str, q_tokens: list[str],
                      window: int = 60) -> str:
        words = content.split()
        best_start, best_hits = 0, 0
        for i in range(len(words)):
            chunk = words[i:i+window]
            hits = sum(1 for w in chunk if any(qt in w.lower() for qt in q_tokens))
            if hits > best_hits:
                best_hits, best_start = hits, i
        snippet_words = words[best_start:best_start+window]
        snippet = " ".join(snippet_words)
        # highlight
        for qt in q_tokens:
            snippet = re.sub(f"({re.escape(qt)})", r"**\1**",
                             snippet, flags=re.I)
        return ("..." if best_start > 0 else "") + snippet + "..."

    def get_tree(self) -> dict:
        return self.tree

    def get_node_by_id(self, node_id: str) -> dict | None:
        for n in self.nodes:
            if n["id"] == node_id:
                return n
        return None

if __name__ == "__main__":
    eng = VectorlessEngine()
    results = eng.search("inventory management EOQ", top_k=3)
    for r in results:
        print(f"[{r['score']}] {r['path']}")
        print(f"  {r['snippet'][:120]}\n")
