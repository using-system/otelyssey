# Search

The rules of [SKILL.md](SKILL.md) hold here. A plugin counts once you have seen its `plugin.json`, whose `$schema` names
`agent-plugins.org`. Results are partial, undated, and poor on recent repositories: never conclude from a count, read
the repository's tree.

## Web search

A general web search names almost nothing usable. What works: the repositories created since the journal's date, then
each vendor of [owners.md](owners.md). For a user, not an organization, `users/` replaces `orgs/`. Vary the first
query's words (`opentelemetry skills`, `tracing mcp`...), at most 30 requests a minute. The last command gives the
vendors' names, to complete `owners.md`.

```bash
gh api -X GET search/repositories -f q='observability plugin created:>2026-11-11' -F per_page=100 --jq '.items[]|[.full_name,.description]|@tsv'
gh api 'orgs/ORG/repos?sort=pushed&per_page=100' --jq '.[]|select([.name,.description]|map(. // "")|join(" ")|test("agent|plugin|skill|mcp";"i"))|.full_name'
gh api 'repos/OWNER/REPO/git/trees/HEAD?recursive=1' --jq '.tree[].path|select(test("(^|/)plugin\\.json$"))'
gh api 'repos/OWNER/REPO/contents/PATH/plugin.json' -H 'Accept: application/vnd.github.raw' | jq -r '[."$schema",.name,.description]|@tsv'
gh api repos/open-telemetry/opentelemetry.io/contents/data/ecosystem/vendors.yaml -H 'Accept: application/vnd.github.raw' | grep '^- name'
```

Write in `$W/term-web.tsv` the repository, a tab and the path of each manifest whose subject fits, and no other.

## Code search

One term at a time: `opentelemetry`, `otel`, `otlp`, `observability`, `telemetry`, `tracing`, `monitoring`, `metrics`,
`logs`, `prometheus`, `grafana`, `incident`. Count first, `n` of the first command. Above 900, split the query with a
second word (`T='logs agent'`), one file each: 1000 results is the most a query gives, and 10 requests a minute the most
for the account.

```bash
T=otlp; q="agent-plugins.org $T filename:plugin.json"
gh api -X GET search/code -f q="$q" -F per_page=1 --jq '[.total_count,.incomplete_results]|@tsv'
n=17; need=$(((n+99)/100+1))
for i in 1 2 3 4 5 6 7 8 9; do [ "$(gh api rate_limit --jq .resources.code_search.remaining)" -ge "$need" ] && break; sleep 10; done
gh api -X GET search/code -f q="$q" -F per_page=100 --paginate --jq '.items[]|[.repository.full_name,.path]|@tsv' > "$W/term-$T.tmp" && mv "$W/term-$T.tmp" "$W/term-$T.tsv"
wc -l < "$W/term-$T.tsv"
```

Then run the count again: it must equal the lines, with `false`. If they differ, search again, twice at most, then name
the term in the report as searched in part.

Once the web search is back, do the same with the owners, those of the store
(`jq -r .repository .store/*.json | cut -d/ -f1 | sort -u`) and of `owners.md`, a few a query, under 256 characters:

```bash
gh api -X GET search/code -f q='agent-plugins.org filename:plugin.json user:grafana user:DataDog' -F per_page=100 --jq '.items[]|[.repository.full_name,.path]|@tsv' > "$W/term-owners1.tmp" && mv "$W/term-owners1.tmp" "$W/term-owners1.tsv"
```

## What is left to read

Leave out what is known, what the journal has (batch 0 takes it), its collections, what an earlier search set aside
(`seen.tsv`: only the commands open it), the hosts' own directories (`.claude-plugin/`...) and the paths with another
character than the allowed ones.

```bash
J=skills/find-plugins/journal.md; tab=$'\t'
awk -F' *[|] *' '/^\| `/{gsub(/`/,""); n=split($3,p,/, | and /); for(i=1;i<=n;i++) print $2 "\t" (p[i]=="root" ? "" : p[i] "/") "plugin.json"}' "$J" | sort -u - "$W/known.tsv" skills/find-plugins/seen.tsv > "$W/skip.tsv"
sed -n "s/^- \`\([^\`]*\)\`.*/^\1$tab/p" "$J" > "$W/collections.txt"
```

```bash
tab=$'\t'
cat "$W"/term-*.tsv | sort -u | grep -E "^[A-Za-z0-9._/-]+$tab([A-Za-z0-9._@+-]+/)*plugin\.json\$" | grep -vE "[/$tab]\.[^/]*-plugin/" | grep -vxFf "$W/skip.tsv" | grep -vf "$W/collections.txt" > "$W/found.tsv"
cut -f1 "$W/found.tsv" | sort | uniq -c | sort -rn | head -20
find "$W" -name 'found-[0-9]*' -delete
awk -v w="$W" '{f = w "/found-" (int((NR-1)/200)+1) ".tsv"; print > f}' "$W/found.tsv"
```

Look first at a repository that alone gives dozens of manifests. If it collects other people's plugins, or wraps other
vendors' servers by the dozen, add it to `collections.txt` (`^OWNER/REPO` and a tab), name it in the report, and run the
second block again. Never cut again once a batch has started: a collection found later only goes in the report.

## Batches

A batch is a part of 200, numbered from 1; `B` is its number. It reads the name and the description of every manifest,
old or new. Run the loop in the background, a slice of 100 at a time (`from` is 1, then 101), each under two minutes. It
costs one core request a manifest, of 5000 an hour.

```bash
B=1; from=1; F="$W/found-$B.tsv"
sed -n "$from,$((from+99))p" "$F" | while IFS=$'\t' read -r repo file; do
  if ! doc=$(gh api "repos/$repo/contents/$file" -H 'Accept: application/vnd.github.raw' 2>/dev/null </dev/null); then
    printf '%s\t%s\n' "$repo" "$file" >> "$W/retry-$B.tsv"
  elif line=$(printf '%s' "$doc" | jq -er --arg r "$repo" --arg f "$file" '[$r,$f,.name,.description]|@tsv' 2>/dev/null); then
    printf '%s\n' "$line" >> "$W/new-$B.tsv"
  else printf '%s\t%s\n' "$repo" "$file" >> "$W/unparsed-$B.tsv"; fi
done
wc -l "$W"/{found,new,retry,unparsed}-"$B".tsv
```

After the last slice, `new`, `retry` and `unparsed` add up to `found`. If there is a `retry`, wait a minute, move it to
`again-$B.tsv` and run the loop on that file (`F`), twice at most; what still fails is not judged. Open by hand what is
`unparsed`.

Set aside, without changing `new-$B.tsv` (the end of the run reads it), what clearly has another subject, by its name
and description: most of what `otel` finds is about hotels. In doubt, or without a description, judge it
([judge.md](judge.md)): what is set aside is never read again.

One more batch, number 0, has no loop: what the last closed report names as not judged, the journal's `recheck` entries,
the plugins of #62 seen fixed, and the journal's others, like your rejected submissions (the first command), whose directory
(`path`, empty at the root) has a commit since the entry's own date, or the issue's closure:

```bash
gh issue list --label rejected --author @me --state closed --limit 200 --json closedAt,body --jq '.[]|.closedAt as $d|.body|capture("github.com/(?<r>[^/]+/[^/]+)/blob/[^/]+/(?<f>[^\\s]*plugin.json)")|[.r,.f,$d]|@tsv'
gh api -X GET 'repos/OWNER/REPO/commits' -f path='PATH' -f since='2026-11-11T00:00:00Z' -F per_page=5 --jq '.[]|[.sha,.commit.committer.date]|@tsv'
gh api 'repos/OWNER/REPO/commits/SHA' --jq '.files[].filename'
```

Read what changed (the last command), and run the steps of `judge.md` only if it touches the reason. Every entry read
has its line in `verdict-0.tsv`. A `recheck` still blocked keeps its entry; without a commit for six months, it loses
the word `recheck` and is read again only when it changes.

## At the end of the run

Once every batch has its `verdict-` file, add to `seen.tsv` what they read and set aside. What has a verdict is not in it:
a plugin withdrawn or given up must be able to come back.

```bash
S=skills/find-plugins/seen.tsv
awk -F'\t' 'FILENAME ~ /verdict-/{p=$4; if(p==".") p=""; judged[$3 FS (p=="" ? "" : p "/") "plugin.json"]; next} !(($1 FS $2) in judged){print $1 FS $2}' "$W"/verdict-*.tsv "$W"/new-*.tsv | LC_ALL=C sort -u - "$S" > "$W/seen.tmp" && mv "$W/seen.tmp" "$S"
```
