import os
import re
import json
import math
import time
import argparse
from pathlib import Path
from collections import Counter

VALID_EXT = {".txt", ".md", ".log"}
SEARCH_OPERATORS = (" AND ", " OR ", " NOT ")

def tokenize(text):
    text = text.lower()
    tokens = re.findall(r"\b[a-zA-Z0-9_-]+\.[a-zA-Z0-9]{1,4}\b|\b[a-zA-Z0-9_-]+\b|[\u0600-\u06FF\u200c]+", text)
    return [token for token in tokens if len(token) > 1]


def load_index(index_dir):
    with open(os.path.join(index_dir, "index.json"), encoding="utf-8") as f:
        index = json.load(f)

    with open(os.path.join(index_dir, "documents.json"), encoding="utf-8") as f:
        documents = json.load(f)

    return index, documents


def get_matched_keys(query_token, index_keys):
    matched = []
    for key in index_keys:
        if key == query_token:
            matched.append(key)
            continue

        if not key.startswith(query_token):
            continue

        next_char = key[len(query_token)]
        if next_char.isdigit() or next_char in "._-":
            matched.append(key)

    return matched


def indexer(docs_dir, out_dir):
    index = {}
    documents = {}
    start_time = time.time()
    
    total_counter = Counter()
    processed_files = 0
    skipped_files = 0

    for root, _, files in os.walk(docs_dir):
        for filename in files:
            if Path(filename).suffix.lower() not in VALID_EXT:
                continue

            file_path = os.path.join(root, filename)

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
            except Exception:
                skipped_files += 1
                continue
            
            token_info = {}
            total_tokens_count = 0

            for line_idx, line in enumerate(lines):
                tokens = tokenize(line)
                total_tokens_count += len(tokens)
                
                for t in tokens:
                    if t not in token_info:
                        token_info[t] = {"freq": 1, "line": line_idx}
                    else:
                        token_info[t]["freq"] += 1

            if total_tokens_count == 0:
                skipped_files += 1
                continue

            processed_files += 1

            for t, info in token_info.items():
                total_counter[t] += info["freq"]

            documents[file_path] = {
                "path": file_path,
                "total_tokens": total_tokens_count,
                "unique_tokens": len(token_info)
            }

            for token, info in token_info.items():
                if token not in index:
                    index[token] = {}
                index[token][file_path] = {
                    "freq": info["freq"],
                    "line": info["line"]
                }

    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=4, ensure_ascii=False)

    with open(os.path.join(out_dir, "documents.json"), "w", encoding="utf-8") as f:
        json.dump(documents, f, indent=4, ensure_ascii=False)

    stats = {
        "processed_files": processed_files,
        "skipped_files": skipped_files,
        "total_tokens": sum(doc["total_tokens"] for doc in documents.values()),
        "unique_tokens": len(index),
        "build_time": round(time.time() - start_time, 6),
        "top_tokens": total_counter.most_common(10)
    }

    with open(os.path.join(out_dir, "index_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=4, ensure_ascii=False)

    print(f"Index built successfully.")
    print(f"Processed files : {processed_files}")
    print(f"Skipped files   : {skipped_files}")
    print(f"Unique tokens   : {len(index)}")
    print(f"Build time      : {stats['build_time']} s")


def calculate_scores(index, tokens, total_docs, candidate_docs=None):
    scores = {}
    unique_query_tokens = set(tokens)
    doc_matched_tokens = {} 

    for token in tokens:
        matched_keys = get_matched_keys(token, index.keys())
        if not matched_keys:
            continue

        docs_for_token = {}
        for key in matched_keys:
            for doc, info in index[key].items():
                tf = info["freq"]
                docs_for_token[doc] = docs_for_token.get(doc, 0) + tf

        df = len(docs_for_token)
        idf = math.log((total_docs + 1) / (df + 1)) + 1 

        for doc, tf in docs_for_token.items():
            if candidate_docs is not None and doc not in candidate_docs:
                continue

            if doc not in scores:
                scores[doc] = 0
                doc_matched_tokens[doc] = set()

            tf_weight = 1 + math.log(tf) if tf > 0 else 0
            scores[doc] += tf_weight * idf
            doc_matched_tokens[doc].add(token)

    for doc in scores:
        match_count = len(doc_matched_tokens[doc])
        total_query_count = len(unique_query_tokens)
        
        if total_query_count > 0:
            coordination_factor = match_count / total_query_count
            scores[doc] *= coordination_factor

    return sorted(scores.items(), key=lambda x: x[1], reverse=True)


def normal_search(index, documents, query_text, top):
    start_time = time.time()
    query_tokens = tokenize(query_text)

    if not query_tokens:
        return [], 0

    results = calculate_scores(index, query_tokens, len(documents))
    execution_time = round(time.time() - start_time, 6)

    return results[:top], execution_time


def boolean_search(index, documents, query_text, top):
    start_time = time.time()
    total_docs = len(documents)
    query_upper = query_text.upper()

    ops_present = [op for op in [" AND ", " OR ", " NOT "] if op in query_upper]
    if len(ops_present) > 1:
        print(f"Mixed complex operators of different types not supported.")
        return [], 0

    if " AND " in query_upper:
        operator = "AND"
        words = query_upper.split(" AND ")
    elif " OR " in query_upper:
        operator = "OR"
        words = query_upper.split(" OR ")
    elif " NOT " in query_upper:
        operator = "NOT"
        words = query_upper.split(" NOT ")
    else:
        return [], 0

    token_lists = [tokenize(w) for w in words if w.strip()]
    all_tokens = []
    for t_list in token_lists:
        all_tokens.extend(t_list)

    if not all_tokens:
        return [], 0

    docs_per_word = []
    for t_list in token_lists:
        word_docs = set()
        for token in t_list:
            matched_keys = get_matched_keys(token, index.keys())
            for key in matched_keys:
                word_docs.update(index[key].keys())
        docs_per_word.append(word_docs)

    if operator == "AND":
        candidate_docs = docs_per_word[0]
        for d_set in docs_per_word[1:]:
            candidate_docs = candidate_docs & d_set
    elif operator == "OR":
        candidate_docs = set()
        for d_set in docs_per_word:
            candidate_docs = candidate_docs | d_set
    elif operator == "NOT":
        candidate_docs = docs_per_word[0]
        for d_set in docs_per_word[1:]:
            candidate_docs = candidate_docs - d_set
    else:
        candidate_docs = set()

    results = calculate_scores(index, all_tokens, total_docs, candidate_docs)
    execution_time = round(time.time() - start_time, 6)

    return results[:top], execution_time


def search(index, documents, query_text, top):
    query_upper = query_text.upper()
    if any(op in query_upper for op in SEARCH_OPERATORS):
        return boolean_search(index, documents, query_text, top)
    return normal_search(index, documents, query_text, top)


def query(index_dir, query_text, top):
    try:
        index, documents = load_index(index_dir)
    except FileNotFoundError:
        print("Index files not found.")
        return

    results, execution_time = search(index, documents, query_text, top)

    if not results:
        print("No results found.")
    else:
        print("\nResults:\n")
        for rank, (doc_path, score) in enumerate(results[:top], start=1):
            print(f"{rank}. {doc_path}")
            print(f"   Score : {score:.4f}")

            snippet = ""            
            raw_query_tokens = tokenize(query_text)
            query_tokens = [t for t in raw_query_tokens if t.upper() not in ["AND", "OR", "NOT"]]

            target_line = -1

            for q_token in query_tokens:
                matched_keys = get_matched_keys(q_token, index.keys())
                found = False
                for key in matched_keys:
                    if doc_path in index[key]:
                        target_line = index[key][doc_path]["line"]
                        found = True
                        break
                if found:
                    break

            if target_line != -1:
                try:
                    with open(doc_path, "r", encoding="utf-8") as f_doc:
                        for i, line in enumerate(f_doc):
                            if i == target_line:
                                snippet = line.strip()
                                break
                except Exception:
                    snippet = "[Error: File moved or deleted, cannot generate snippet]"

            if snippet:
                print(f"   Snippet : {snippet}")
            print()

    result_json = {
        "query": query_text,
        "execution_time": execution_time,
        "result_count": len(results),
        "results": []
    }

    for doc_path, score in results[:top]:
        result_json["results"].append({
            "path": doc_path,
            "score": round(score, 4)
        })

    with open("last_query_result.json", "w", encoding="utf-8") as f:
        json.dump(result_json, f, indent=4, ensure_ascii=False)

    print("Query finished.")


def batch(index_dir, queries_file, output_file, top=10):
    try:
        index, documents = load_index(index_dir)
    except FileNotFoundError:
        print("Index files not found.")
        return

    try:
        with open(queries_file, "r", encoding="utf-8") as f:
            queries = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print("Queries file not found.")
        return

    batch_results = []
    total_results = 0
    total_time = 0
    queries_without_result = 0

    for query_text in queries:
        results, execution_time = search(index, documents, query_text, top)
        total_results += len(results)
        total_time += execution_time

        if not results:
            queries_without_result += 1

        batch_results.append({
            "query": query_text,
            "execution_time": execution_time,
            "result_count": len(results),
            "results": [{"path": doc_path, "score": round(score, 4)} for doc_path, score in results[:top]]
        })

    summary = {
        "query_count": len(queries),
        "average_results": round(total_results / len(queries), 2) if queries else 0,
        "queries_without_result": queries_without_result,
        "average_time": round(total_time / len(queries), 6) if queries else 0
    }

    output = {
        "summary": summary,
        "queries": batch_results
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)

    print("Batch completed successfully.")


def benchmark(index_dir, queries_file, top):
    with open(os.path.join(index_dir, "index_stats.json"), encoding="utf-8") as f:
        stats = json.load(f)

    with open(queries_file, encoding="utf-8") as f:
        queries = [line.strip() for line in f if line.strip()]
    build_time = stats["build_time"]
    document_count = stats["processed_files"]
    total_query_time = 0
    total_results = 0
    fastest = None
    slowest = 0
    index, documents = load_index(index_dir)

    for query_text in queries:
        results, elapsed = search(index, documents, query_text, top)
        total_query_time += elapsed
        total_results += len(results)

        if fastest is None or elapsed < fastest:
            fastest = elapsed
        if elapsed > slowest:
            slowest = elapsed

    report = {
        "documents": document_count,
        "build_time": build_time,
        "query_count": len(queries),
        "average_query_time": round(total_query_time / len(queries), 6) if len(queries) > 0 else 0.0,
        "average_results": round(total_results / len(queries), 2) if len(queries) > 0 else 0.0,
        "fastest_query": round(fastest, 6) if fastest is not None else 0.0,
        "slowest_query": round(slowest, 6)
    }

    with open("benchmark.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    print("\n==== Benchmark ====\n")
    print(f"Documents          : {document_count}")
    print(f"Build time         : {build_time} s")
    print(f"Queries            : {len(queries)}")
    print(f"Average query time : {report['average_query_time']} s")
    print(f"Average results    : {report['average_results']}")
    print(f"Fastest query      : {report['fastest_query']} s")
    print(f"Slowest query      : {report['slowest_query']} s")


def search_engine(args):
    if args.command == "index":
        indexer(args.docs, args.out)
    elif args.command == "query":
        query(args.index, args.q, args.top)
    elif args.command == "batch":
        batch(args.index, args.queries, args.out, args.top)
    elif args.command == "benchmark":
        benchmark(args.index, args.queries, args.top)
    else:
        print("Invalid command")
        return(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Search Engine")
    subparsers = parser.add_subparsers(dest="command")

    parser_index = subparsers.add_parser("index", help="Build search index")
    parser_index.add_argument("--docs", required=True, help="Documents directory")
    parser_index.add_argument("--out", required=True, help="Output index directory")

    parser_query = subparsers.add_parser("query", help="Search a query")
    parser_query.add_argument("--index", required=True, help="Index directory")
    parser_query.add_argument("--q", required=True, help="Query text")
    parser_query.add_argument("--top", type=int, default=10, help="Number of results")

    parser_batch = subparsers.add_parser("batch", help="Run batch queries")
    parser_batch.add_argument("--index", required=True, help="Index directory")
    parser_batch.add_argument("--queries", required=True, help="Queries file")
    parser_batch.add_argument("--out", required=True, help="Output json file")
    parser_batch.add_argument("--top", type=int, default=10, help="Number of results")

    parser_benchmark = subparsers.add_parser("benchmark")
    parser_benchmark.add_argument("--index", required=True)
    parser_benchmark.add_argument("--queries", required=True)
    parser_benchmark.add_argument("--top", type=int, default=10)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
    else:
        search_engine(args)
