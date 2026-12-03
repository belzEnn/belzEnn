import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = "belzEnn"
TOKEN = os.environ["GH_TOKEN"]


def gql(query, variables=None):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def get_stars():
    total, cursor = 0, None
    while True:
        d = gql(
            """query($login:String!, $cursor:String){
              user(login:$login){
                repositories(first:100, after:$cursor, ownerAffiliations:OWNER, isFork:false){
                  nodes{stargazerCount}
                  pageInfo{hasNextPage endCursor}
                }
              }
            }""",
            {"login": USER, "cursor": cursor},
        )["user"]["repositories"]
        total += sum(n["stargazerCount"] for n in d["nodes"])
        if not d["pageInfo"]["hasNextPage"]:
            return total
        cursor = d["pageInfo"]["endCursor"]


def get_commits():
    created = gql(
        "query($l:String!){user(login:$l){createdAt}}", {"l": USER}
    )["user"]["createdAt"]
    start_year = int(created[:4])
    now = datetime.now(timezone.utc)
    total = 0
    for year in range(start_year, now.year + 1):
        d = gql(
            """query($l:String!, $from:DateTime!, $to:DateTime!){
              user(login:$l){
                contributionsCollection(from:$from, to:$to){totalCommitContributions}
              }
            }""",
            {
                "l": USER,
                "from": f"{year}-01-01T00:00:00Z",
                "to": f"{year}-12-31T23:59:59Z",
            },
        )
        total += d["user"]["contributionsCollection"]["totalCommitContributions"]
    return total


def main():
    stars, commits = get_stars(), get_commits()
    with open("README.md", encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"(Commits:\s*)\d+", lambda m: f"{m.group(1)}{commits}", text)
    text = re.sub(r"(Stars:\s*)\d+", lambda m: f"{m.group(1)}{stars}", text)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(text)
    print(f"commits={commits} stars={stars}")


if __name__ == "__main__":
    main()
