---
name: prod-health
description: Check your product production health on AWS. Auto-targets the prod account (<PROD_ACCOUNT_ID>) in eu-west-1 (app-eu deployment, <your-prod-domain>). Read-only — runs ECS service health, ALB target health, RDS, Redis, CloudWatch alarms, an HTTPS probe, and detailed CPU/memory utilization. Invoke when the engineer says "check prod", "prod health", "is prod ok", "any alarms in prod", "app-eu status", "prod CPU", "prod memory", or similar. Subcommands are full (default), quick, ecs, alb, rds, redis, alarms, probe, resources.
---

# prod-health

Read-only AWS health sweep for your product **prod / app-eu**.

## Fixed context (do NOT ask the user)

- **AWS profile**: `<prod-profile>`
- **Account**: `<PROD_ACCOUNT_ID>`
- **Region**: `eu-west-1`
- **ALB suffix for CW dimension**: `app/giq-saas-prod-euw1-alb/<id>` (discover at runtime)
- **ECS cluster name**: `giq-saas-prod-euw1-cluster` (discover at runtime — survives renames)
- **Resource match prefix**: `giq-saas-prod-euw1-` (matches db, db-blue, redis, alb, etc.)

All commands MUST include `--profile <prod-profile> --region eu-west-1`. **Read-only API verbs only** — `describe-*`, `list-*`, `get-*`. Refuse any user request mid-skill to mutate state ("restart", "scale", "reboot") — say it must be done outside this skill.

## Efficiency rules (CRITICAL — follow these)

The skill is fast only if you respect this:

1. **One shell command per phase, not many.** Each phase below is written as a single `bash` command that internally loops. Do NOT fan out one Bash tool call per metric — that's 10× slower.
2. **Run independent phases in parallel.** When running `full`, fire all 6 phase commands as parallel Bash tool calls in a single message.
3. **Discover once, reuse via shell variables** within the same shell command. Do not re-run `describe-services` or `describe-db-instances` per metric.
4. **`--query` filters at the API**, not in awk afterward. Use it.

## Shell pitfalls (gotchas that have bitten this skill)

These are mistakes I've made before — read them before writing any phase command:

- **Use a function, not a variable, for shared CLI flags.** `PROFILE="--profile X --region Y"` then `aws cmd $PROFILE` does NOT word-split under zsh. Use `awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }` and call `awsp cmd ...`.
- **`--statistics` uses SPACES, not commas.** `--statistics Average Maximum` — not `Average,Maximum`. (AWS CLI quirk.)
- **`describe-services` rejects multiple full ARNs.** Pass short service names.
- **Splitting `--output text` ARN lists**: AWS CLI emits list items tab-separated on ONE line. `awk -F/ '{print $NF}'` returns only the LAST one. Correct splitter: `awk '{for(i=1;i<=NF;i++){n=split($i,a,"/"); print a[n]}}'` — works whether items are tab-separated or newline-separated.
- **Don't rely on `tr '\t' '\n'`** in this environment — interactive zsh hooks have caused it to silently swallow output. The awk splitter above avoids the pipe entirely.
- **Passing a list of names to one AWS command** (e.g. `describe-services --services <many>`): zsh does NOT word-split unquoted vars when used as command args. `--services $NAMES` will pass the entire newline-blob as ONE arg and the CLI will reject it. Use `xargs` to assemble the call, with the `aws` prefix written out (xargs cannot see shell functions): `echo "$NAMES" | xargs aws --profile <prod-profile> --region eu-west-1 ecs describe-services --cluster "$C" --query '...' --output table --services`. The flag must be LAST so xargs appends the names as positional args to it.
- **Iterating a list variable** (`for X in $VAR; do ...`): zsh does NOT word-split here either — the loop runs once with the whole blob. Use `while IFS= read -r X; do ...; done <<< "$VAR"` instead. Normalize the variable first by piping through `awk '{for(i=1;i<=NF;i++) print $i}'` so each name lands on its own line.

## Step 0 — SSO check

Run first, alone:

```bash
aws sts get-caller-identity --profile <prod-profile> --region eu-west-1 --query Account --output text
```

If it errors with an SSO/expired-token message, STOP and tell the user:

> Your `<prod-profile>` SSO session is expired. Run `aws sso login --profile <prod-profile>` and call me again.

## Subcommand dispatch

Parse `$ARGUMENTS`. If empty → `full`. Recognized: `full`, `quick`, `ecs`, `alb`, `rds`, `redis`, `alarms`, `probe`, `resources`. Anything else: list the options and stop.

If `$ARGUMENTS` mentions a region/env other than prod / eu-west-1, refuse — this skill is hardcoded to prod app-eu.

---

## Phase preamble (always include at top of every phase shell)

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }
SPLIT_ARN_LAST_SEG='{for(i=1;i<=NF;i++){n=split($i,a,"/"); print a[n]}}'
```

## `quick` — 5-second smoke test

```bash
echo "== HTTPS probe =="
curl -sS -o /dev/null -w "  HTTP %{http_code} in %{time_total}s\n" https://<your-prod-domain>/
echo "== Active alarms =="
aws cloudwatch describe-alarms --profile <prod-profile> --region eu-west-1 \
  --state-value ALARM \
  --query 'MetricAlarms[].[AlarmName,StateReason]' --output table
```

## `probe` — frontend HTTPS only

```bash
curl -sS -o /tmp/prod-probe.html -w "HTTP %{http_code} in %{time_total}s  size=%{size_download}\n" \
  https://<your-prod-domain>/
head -c 200 /tmp/prod-probe.html
```

**Note in the report**: this only validates CloudFront — the SPA is served for any path, so a 200 here does not prove Django is up. The authoritative backend check is **ALB target health** (in the `alb` phase).

## `alarms`

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }
echo "== ALARM state =="
awsp cloudwatch describe-alarms --state-value ALARM \
  --query 'MetricAlarms[].{Name:AlarmName,Reason:StateReason,Since:StateUpdatedTimestamp}' \
  --output table
echo "== INSUFFICIENT_DATA =="
awsp cloudwatch describe-alarms --state-value INSUFFICIENT_DATA \
  --query 'MetricAlarms[].AlarmName' --output text
```

## `ecs` — service health

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }
SPLIT='{for(i=1;i<=NF;i++){n=split($i,a,"/"); print a[n]}}'

CLUSTER=$(awsp ecs list-clusters \
  --query "clusterArns[?contains(@, 'giq-saas-prod-euw1')] | [0]" --output text \
  | awk "$SPLIT")
echo "Cluster: $CLUSTER"

SVC_NAMES=$(awsp ecs list-services --cluster "$CLUSTER" \
  --query 'serviceArns[]' --output text | awk "$SPLIT")
echo "Services:"; echo "$SVC_NAMES"

# describe-services takes multiple names; use xargs to assemble (zsh won't word-split for direct args)
echo "$SVC_NAMES" | xargs aws --profile <prod-profile> --region eu-west-1 \
  ecs describe-services --cluster "$CLUSTER" \
  --query 'services[].{Name:serviceName,Status:status,Desired:desiredCount,Running:runningCount,Pending:pendingCount,Deployments:length(deployments)}' \
  --output table --services

# Flag stuck deploys / scale issues
echo "$SVC_NAMES" | xargs aws --profile <prod-profile> --region eu-west-1 \
  ecs describe-services --cluster "$CLUSTER" \
  --query 'services[?runningCount<desiredCount || length(deployments)>`1` || status!=`ACTIVE`].{Name:serviceName,Issue:status,Desired:desiredCount,Running:runningCount,LastEvent:events[0].message}' \
  --output json --services
```

If anything is flagged, fetch the last 5 stopped tasks for that service to see why:

```bash
awsp ecs list-tasks --cluster "$CLUSTER" --service-name <svc> --desired-status STOPPED \
  --max-items 5 --query 'taskArns' --output text
# Then describe-tasks on those ARNs (passing ARNs to describe-tasks IS allowed).
```

## `alb` — target health + 5xx

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }

ALB_ARN=$(awsp elbv2 describe-load-balancers \
  --query "LoadBalancers[?contains(LoadBalancerName, 'giq-saas-prod')] | [0].LoadBalancerArn" \
  --output text)
ALB_NAME=$(awsp elbv2 describe-load-balancers \
  --query "LoadBalancers[?contains(LoadBalancerName, 'giq-saas-prod')] | [0].LoadBalancerName" \
  --output text)
ALB_DIM=$(echo "$ALB_ARN" | sed 's|.*loadbalancer/||')
echo "ALB: $ALB_NAME"

TG_ARNS=$(awsp elbv2 describe-target-groups --load-balancer-arn "$ALB_ARN" \
  --query 'TargetGroups[].TargetGroupArn' --output text \
  | awk '{for(i=1;i<=NF;i++) print $i}')
while IFS= read -r TG; do
  [ -z "$TG" ] && continue
  echo "=== TG $(basename $TG) ==="
  awsp elbv2 describe-target-health --target-group-arn "$TG" \
    --query 'TargetHealthDescriptions[].{Id:Target.Id,Port:Target.Port,State:TargetHealth.State,Reason:TargetHealth.Reason}' \
    --output table
done <<< "$TG_ARNS"

START=$(date -u -v-15M +%Y-%m-%dT%H:%M:%SZ); END=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "=== Last 15m response codes ==="
# In-line metric names are space-separated literal — `for ... in literals` is fine; zsh only fails to split unquoted variables.
for METRIC in HTTPCode_Target_2XX_Count HTTPCode_Target_4XX_Count HTTPCode_Target_5XX_Count HTTPCode_ELB_5XX_Count; do
  SUM=$(awsp cloudwatch get-metric-statistics \
    --namespace AWS/ApplicationELB --metric-name $METRIC \
    --dimensions Name=LoadBalancer,Value=$ALB_DIM \
    --start-time $START --end-time $END --period 60 --statistics Sum \
    --query 'sum(Datapoints[].Sum) || `0`' --output text)
  printf "  %-30s %s\n" "$METRIC" "$SUM"
done
```

## `rds` — Postgres health + headroom

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }

awsp rds describe-db-instances \
  --query "DBInstances[?contains(DBInstanceIdentifier, 'giq-saas-prod')].{Id:DBInstanceIdentifier,Status:DBInstanceStatus,Class:DBInstanceClass,Engine:Engine,Version:EngineVersion,Storage:AllocatedStorage,MultiAZ:MultiAZ}" \
  --output table

IDS=$(awsp rds describe-db-instances \
  --query "DBInstances[?contains(DBInstanceIdentifier, 'giq-saas-prod')].DBInstanceIdentifier" \
  --output text | awk '{for(i=1;i<=NF;i++) print $i}')

START=$(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ); END=$(date -u +%Y-%m-%dT%H:%M:%SZ)
while IFS= read -r ID; do
  [ -z "$ID" ] && continue
  echo "=== $ID (last 1h) ==="
  for METRIC in CPUUtilization FreeableMemory FreeStorageSpace DatabaseConnections ReadIOPS WriteIOPS; do
    STATS=$(awsp cloudwatch get-metric-statistics \
      --namespace AWS/RDS --metric-name $METRIC \
      --dimensions Name=DBInstanceIdentifier,Value=$ID \
      --start-time $START --end-time $END --period 300 \
      --statistics Average Maximum \
      --query 'Datapoints' --output text \
      | awk '{s+=$1; if($2>m) m=$2; n++} END{ if(n) printf "avg %.2f / peak %.2f", s/n, m; else print "no data" }')
    printf "  %-22s %s\n" "$METRIC" "$STATS"
  done
done <<< "$IDS"
```

**Flag**: CPU avg > 60%, FreeMem avg < 500MB (524288000 bytes), FreeStorage avg < 10GB (10737418240 bytes).

## `redis` — ElastiCache

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }

awsp elasticache describe-cache-clusters --show-cache-node-info \
  --query "CacheClusters[?contains(CacheClusterId, 'giq-saas-prod')].{Id:CacheClusterId,Status:CacheClusterStatus,NodeType:CacheNodeType,Engine:Engine,Version:EngineVersion}" \
  --output table

IDS=$(awsp elasticache describe-cache-clusters \
  --query "CacheClusters[?contains(CacheClusterId, 'giq-saas-prod')].CacheClusterId" \
  --output text | awk '{for(i=1;i<=NF;i++) print $i}')

START=$(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ); END=$(date -u +%Y-%m-%dT%H:%M:%SZ)
while IFS= read -r ID; do
  [ -z "$ID" ] && continue
  echo "=== $ID (last 1h) ==="
  for METRIC in EngineCPUUtilization DatabaseMemoryUsagePercentage CurrConnections Evictions BytesUsedForCache; do
    STATS=$(awsp cloudwatch get-metric-statistics \
      --namespace AWS/ElastiCache --metric-name $METRIC \
      --dimensions Name=CacheClusterId,Value=$ID \
      --start-time $START --end-time $END --period 300 \
      --statistics Average Maximum \
      --query 'Datapoints' --output text \
      | awk '{s+=$1; if($2>m) m=$2; n++} END{ if(n) printf "avg %.2f / peak %.2f", s/n, m; else print "no data" }')
    printf "  %-32s %s\n" "$METRIC" "$STATS"
  done
done <<< "$IDS"
```

**Flag**: EngineCPUUtilization avg > 60%, DatabaseMemoryUsagePercentage avg > 70%, Evictions peak > 0.

## `resources` — deep ECS CPU/memory utilization

This is the "is anything running hot" view. **Last 1 hour, period 300s.**

```bash
awsp() { aws "$@" --profile <prod-profile> --region eu-west-1; }
SPLIT='{for(i=1;i<=NF;i++){n=split($i,a,"/"); print a[n]}}'
START=$(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ); END=$(date -u +%Y-%m-%dT%H:%M:%SZ)

CLUSTER=$(awsp ecs list-clusters \
  --query "clusterArns[?contains(@, 'giq-saas-prod-euw1')] | [0]" --output text \
  | awk "$SPLIT")
SVC_NAMES=$(awsp ecs list-services --cluster "$CLUSTER" \
  --query 'serviceArns[]' --output text | awk "$SPLIT")

echo "=== ECS resource utilization (last 1h) ==="
printf "%-42s %-14s %-22s %-22s\n" "Service" "Limits" "CPU avg/peak" "Memory avg/peak"
while IFS= read -r SVC; do
  [ -z "$SVC" ] && continue
  TD=$(awsp ecs describe-services --cluster "$CLUSTER" --services "$SVC" \
    --query 'services[0].taskDefinition' --output text)
  LIMITS=$(awsp ecs describe-task-definition --task-definition "$TD" \
    --query 'taskDefinition.[cpu, memory]' --output text \
    | awk '{printf "%s/%sMB", $1, $2}')

  CPU=$(awsp cloudwatch get-metric-statistics \
    --namespace AWS/ECS --metric-name CPUUtilization \
    --dimensions Name=ClusterName,Value=$CLUSTER Name=ServiceName,Value=$SVC \
    --start-time $START --end-time $END --period 300 \
    --statistics Average Maximum --query 'Datapoints' --output text \
    | awk '{s+=$1; if($2>m) m=$2; n++} END{ if(n) printf "%.1f%% / %.1f%%", s/n, m; else print "n/a" }')

  MEM=$(awsp cloudwatch get-metric-statistics \
    --namespace AWS/ECS --metric-name MemoryUtilization \
    --dimensions Name=ClusterName,Value=$CLUSTER Name=ServiceName,Value=$SVC \
    --start-time $START --end-time $END --period 300 \
    --statistics Average Maximum --query 'Datapoints' --output text \
    | awk '{s+=$1; if($2>m) m=$2; n++} END{ if(n) printf "%.1f%% / %.1f%%", s/n, m; else print "n/a" }')

  printf "%-42s %-14s %-22s %-22s\n" "$SVC" "$LIMITS" "$CPU" "$MEM"
done <<< "$SVC_NAMES"
```

**Flag** (per service):
- Memory avg > 70% → ⚠ memory pressure (sustained — risk of OOM kill)
- Memory avg > 85% → ✗ critical
- CPU avg > 60% sustained → ⚠ (peak alone doesn't matter; bursty workers normally peak 100%)

## `full` — everything

Fan out as **parallel Bash tool calls in a single message**:
1. Step 0 SSO check (always first, alone)
2. Then in parallel:
   - `probe`
   - `alarms` (combined ALARM + INSUFFICIENT_DATA)
   - `ecs`
   - `alb`
   - `rds`
   - `redis`
   - `resources`

Do NOT run them sequentially. Do NOT split each phase into multiple Bash calls.

## Output format

Be terse. Headline first, details after.

```
prod / app-eu (eu-west-1) — <ISO timestamp>

✓ Frontend probe       200 in 0.18s (CloudFront — does not prove backend up)
✓ ALB target health    1/1 healthy, 0 5xx in last 15m
✓ ECS services         4/4 running = desired
⚠ ECS memory           celery-beat 72% avg (limit 512MB) — investigate
✓ RDS                  CPU 3% avg, 16GB free, both instances available
✓ Redis                CPU 0.3%, mem 1.8%, 0 evictions
✓ Alarms               0 in ALARM, 0 in INSUFFICIENT_DATA

Details
-------
ECS resources (last 1h):
  django               1024/2048MB    CPU 1.6% / 100%   Memory 50% / 62%
  celery-worker         512/2048MB    CPU 3.1% /  99%   Memory 25% / 29%
  celery-beat           256/512MB     CPU 2.4% / 100%   Memory 61% / 63%   ← tightest
  celery-worker-heavy  1024/2048MB    CPU 0.6% /  92%   Memory 18% / 31%

RDS:
  giq-saas-prod-euw1-db        CPU 3.5% avg / 5.4% peak    FreeMem 2.65GB    Conns 0
  giq-saas-prod-euw1-db-blue   CPU 3.8% avg / 5.5% peak    FreeMem 3.10GB    Conns 0   MultiAZ

Redis:
  CPU 0.3% / 0.4%   Memory 1.8%   Connections 37–43   Evictions 0
```

End with a one-line verdict: `All green.` / `1 issue: <X>.` / `Investigate: <X> and <Y>.`

Symbols: `✓ / ⚠ / ✗`. Text only.

## Hard rules

- Read-only AWS verbs only. No `update-*`, `restart-*`, `reboot-*`, `set-*`, `put-*`, `delete-*`, `create-*`.
- Don't include account IDs / full ARNs in the headline section. OK in details.
- If a phase fails, report the error in its row and continue. Don't retry.
- If `aws` CLI is missing, say so and stop.
- Refuse cross-env requests — point user to plain AWS CLI.
