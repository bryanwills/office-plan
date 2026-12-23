#!/usr/bin/env python3
"""Chief of staff: Buzz intake, research -> plan -> approval -> build state machine,
Kubernetes Job dispatcher, schedule and quiet hours, results-only reporting.

Runs as the chief-of-staff Deployment (namespace buzz-agents). Talks to Buzz with buzz-cli,
creates worker Jobs in namespace agent-jobs, mints 1-hour GitHub App tokens per Job.
Only Bryan's pubkey (OWNER_PUBKEY_HEX) can approve, pause, resume, stop or flip overnight mode.
The Nexus bridge pubkey (BRIDGE_PUBKEY_HEX) can only submit ideas and ask for status.
"""
import base64
import datetime as dt
import json
import os
import re
import secrets
import sqlite3
import subprocess
import time
import urllib.request
from zoneinfo import ZoneInfo

import jwt  # PyJWT[crypto]
import yaml
from kubernetes import client, config as kcfg
from kubernetes.client.rest import ApiException

E = os.environ.get
CHANNEL = E("PROJECTS_CHANNEL_ID", "")
OWNER = E("OWNER_PUBKEY_HEX", "").lower()
BRIDGE = E("BRIDGE_PUBKEY_HEX", "").lower()
JOBS_NS = E("JOBS_NAMESPACE", "agent-jobs")
WORKER_IMAGE = E("WORKER_IMAGE", "")
RESEARCH_REPO = E("RESEARCH_REPO", "bryanwills/idea-forge")
SKILLS_REPO = E("SKILLS_REPO", "bryanwills/agent-skills")
MODEL_BASE_URL = E("OPENAI_COMPAT_BASE_URL", "http://100.73.71.29:11434/v1")
SEARXNG_URL = E("SEARXNG_URL", "http://100.73.71.29:8888")
GH_APP_ID = E("GITHUB_APP_ID", "")
GH_INSTALLATION_ID = E("GITHUB_APP_INSTALLATION_ID", "")
GH_APP_SLUG = E("GITHUB_APP_SLUG", "bryanwills-agents")
GH_KEY_FILE = E("GITHUB_APP_KEY_FILE", "/etc/github-app/private-key.pem")
NTFY_URL = E("NTFY_URL", "")  # optional, approval-needed pushes only
SCHEDULE_FILE = E("SCHEDULE_FILE", "/etc/chief/schedule.yaml")
DB_PATH = E("CHIEF_DB", "/var/lib/chief/chief.db")
POLL = 10
MANAGED = {"app.kubernetes.io/managed-by": "chief-of-staff"}


# ---------- config, db, time ----------
def sched():
    with open(SCHEDULE_FILE) as f:
        return yaml.safe_load(f)


def tz():
    return ZoneInfo(sched().get("timezone", "America/Kentucky/Louisville"))


def now():
    return dt.datetime.now(tz())


def in_window(t, start, end):
    s, e = dt.time.fromisoformat(start), dt.time.fromisoformat(end)
    x = t.time()
    return (s <= x < e) if s < e else (x >= s or x < e)


DB = None


def db():
    global DB
    if DB is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        DB = sqlite3.connect(DB_PATH, isolation_level=None)
        DB.row_factory = sqlite3.Row
        DB.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, title TEXT, idea TEXT, repo TEXT,
          state TEXT, thread_root TEXT, passes INT DEFAULT 0, first_day TEXT, last_day TEXT,
          sources INT DEFAULT 0, summary TEXT DEFAULT '', plan TEXT DEFAULT '', notes TEXT DEFAULT '',
          changed INT DEFAULT 0, created INT, updated INT);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, seq INT,
          spec TEXT, state TEXT DEFAULT 'pending', pr_url TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS jobs(name TEXT PRIMARY KEY, project TEXT, kind TEXT, task INT,
          state TEXT, created INT, result TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
        """)
    return DB


def kv(k, default=None):
    r = db().execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default


def kv_set(k, v):
    db().execute("INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))


def project(pid):
    return db().execute("SELECT * FROM projects WHERE id=?", (pid.upper(),)).fetchone()


def set_project(pid, **cols):
    cols["updated"] = int(time.time())
    cols["changed"] = 1
    sets = ",".join(f"{k}=?" for k in cols)
    db().execute(f"UPDATE projects SET {sets} WHERE id=?", (*cols.values(), pid))


# ---------- buzz ----------
def buzz(*args, stdin=None, timeout=60):
    r = subprocess.run(["buzz", *args], input=stdin, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        print(f"buzz {' '.join(args[:2])} failed: {r.stderr.strip()[:300]}")
    return r


def post(text, reply_to=None):
    args = ["messages", "send", "--channel", CHANNEL, "--content", "-"]
    if reply_to:
        args += ["--reply-to", reply_to]
    r = buzz(*args, stdin=text)
    try:
        return json.loads(r.stdout).get("id") or json.loads(r.stdout).get("event_id")
    except Exception:
        return None


def read_new():
    since = int(kv("last_read", int(time.time()) - 60))
    r = buzz("messages", "get", "--channel", CHANNEL, "--since", str(since), "--format", "agent")
    try:
        events = json.loads(r.stdout or "[]")
    except json.JSONDecodeError:
        return []
    if events:
        kv_set("last_read", max(int(e.get("created_at", since)) for e in events) + 1)
    return events


def notify(title, text):
    """ntfy push for approval-needed only, never in notify quiet hours (those wait for the digest)."""
    q = sched().get("notify_quiet", {"start": "22:30", "end": "07:30"})
    if not NTFY_URL or in_window(now(), q["start"], q["end"]):
        return
    req = urllib.request.Request(NTFY_URL, data=text.encode(), headers={"Title": title}, method="POST")
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"ntfy failed: {e}")


# ---------- github app ----------
def gh_token(repos, perms):
    """1-hour installation token limited to the given repo names and permissions."""
    with open(GH_KEY_FILE) as f:
        key = f.read()
    t = int(time.time())
    app_jwt = jwt.encode({"iat": t - 60, "exp": t + 540, "iss": GH_APP_ID}, key, algorithm="RS256")
    body = json.dumps({"repositories": [r.split("/", 1)[1] for r in repos], "permissions": perms}).encode()
    req = urllib.request.Request(
        f"https://api.github.com/app/installations/{GH_INSTALLATION_ID}/access_tokens",
        data=body, method="POST",
        headers={"Authorization": f"Bearer {app_jwt}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["token"]


# ---------- kubernetes ----------
kcfg.load_incluster_config()
BATCH, CORE = client.BatchV1Api(), client.CoreV1Api()


def schedule_allows(kind):
    s = sched()
    qh = s.get("quiet_hours", {})
    n = now()
    overnight = float(kv("overnight_until", 0)) > time.time()
    if qh.get("enabled") and not overnight and in_window(n, qh["start"], qh["end"]):
        return kind in qh.get("light_model_jobs", []), "light"
    return True, "heavy"


def running_jobs():
    return db().execute("SELECT COUNT(*) c FROM jobs WHERE state='running'").fetchone()["c"]


def lane_of(p):
    """Work lane for a project. Named repos (schedule.yaml lanes.repos) get a fixed lane, so two ideas for
    the same repo never run at once (no branch fights). Other projects get a lane per repo or per project."""
    repos = {k.lower(): v for k, v in (sched().get("lanes", {}).get("repos") or {}).items()}
    repo = (p["repo"] or "").lower()
    return repos.get(repo) or repo or p["id"]


def create_job(p, kind, task=None):
    s = sched()
    ok, weight = schedule_allows(kind)
    if not ok or kv("paused") == "1" or running_jobs() >= int(s.get("max_concurrent_jobs", 2)):
        return False
    model = s["models"]["light" if weight == "light" else "heavy"]
    pid = p["id"]
    slug = re.sub(r"[^a-z0-9]+", "-", p["title"].lower()).strip("-")[:30] or "work"
    env = {"KIND": kind, "PROJECT_ID": pid, "TITLE": p["title"], "MODEL": model,
           "MODEL_BASE_URL": MODEL_BASE_URL, "MODEL_API_KEY": "ollama", "SEARXNG_URL": SEARXNG_URL,
           "GIT_AUTHOR_NAME": f"{GH_APP_SLUG}[bot]",
           "GIT_AUTHOR_EMAIL": f"{GH_APP_ID}+{GH_APP_SLUG}[bot]@users.noreply.github.com"}
    context = p["idea"] + ("\n\nResearch summary:\n" + p["summary"] if p["summary"] else "")
    if kind == "research":
        env.update(REPO=RESEARCH_REPO, BRANCH=f"claude/{pid.lower()}-research", PASS=str(p["passes"] + 1),
                   WORK_DIR_IN_REPO=f"research/{pid.lower()}-{slug}")
    elif kind == "plan":
        repo = p["repo"] or RESEARCH_REPO
        env.update(REPO=repo, BRANCH=f"claude/{pid.lower()}-plan",
                   WORK_DIR_IN_REPO="." if p["repo"] else f"plans/{pid.lower()}-{slug}")
        context += "\n\nResearch is in the research repo branch " + f"claude/{pid.lower()}-research"
    else:
        spec = json.loads(task["spec"])
        tslug = re.sub(r"[^a-z0-9]+", "-", spec.get("title", "task").lower()).strip("-")[:30]
        env.update(REPO=p["repo"], BRANCH=f"claude/{pid.lower()}-{task['seq']}-{tslug}",
                   TASK_B64=base64.b64encode(json.dumps(spec).encode()).decode())
        context += "\n\nApproved plan:\n" + p["plan"]
    env["PROMPT_B64"] = base64.b64encode(context.encode()).decode()
    limits = s.get("job_limits_minutes", {"research": 120, "plan": 60, "build": 180})
    name = f"{kind}-{pid.lower()}-{secrets.token_hex(3)}"
    labels = {**MANAGED, "agent/project": pid.lower(), "agent/kind": kind}
    home = client.V1VolumeMount(name="home", mount_path="/home/dev")
    skills = client.V1VolumeMount(name="skills", mount_path="/home/dev/.agents")
    sec = client.V1SecurityContext(run_as_non_root=True, run_as_user=1000, run_as_group=1000,
                                   allow_privilege_escalation=False, read_only_root_filesystem=True,
                                   capabilities=client.V1Capabilities(drop=["ALL"]))
    tok_env = lambda key, var: client.V1EnvVar(name=var, value_from=client.V1EnvVarSource(  # noqa: E731
        secret_key_ref=client.V1SecretKeySelector(name=f"{name}-gh", key=key)))
    init = client.V1Container(
        name="skills", image=WORKER_IMAGE, security_context=sec, volume_mounts=[skills],
        command=["/bin/bash", "-ec",
                 'git clone --quiet --depth 1 "https://x-access-token:${SKILLS_TOKEN}@github.com/${SKILLS_REPO}.git" /home/dev/.agents '
                 '&& git -C /home/dev/.agents remote set-url origin "https://github.com/${SKILLS_REPO}.git" '
                 '|| echo "no skills repo, continuing without shared skills"'],
        env=[client.V1EnvVar(name="SKILLS_REPO", value=SKILLS_REPO), tok_env("skills", "SKILLS_TOKEN")])
    main = client.V1Container(
        name="worker", image=WORKER_IMAGE, security_context=sec,
        env=[client.V1EnvVar(name=k, value=v) for k, v in env.items()] + [tok_env("repo", "GH_TOKEN")],
        volume_mounts=[home, skills, client.V1VolumeMount(name="tmp", mount_path="/tmp")],
        resources=client.V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "1Gi", "ephemeral-storage": "2Gi"},
            limits={"cpu": "2", "memory": "4Gi", "ephemeral-storage": "10Gi"}))
    job = client.V1Job(
        metadata=client.V1ObjectMeta(name=name, namespace=JOBS_NS, labels=labels),
        spec=client.V1JobSpec(
            suspend=True, backoff_limit=0, ttl_seconds_after_finished=86400,
            active_deadline_seconds=60 * int(limits.get(kind, 120)),
            template=client.V1PodTemplateSpec(
                metadata=client.V1ObjectMeta(labels=labels),
                spec=client.V1PodSpec(
                    restart_policy="Never", automount_service_account_token=False,
                    service_account_name="agent-worker", init_containers=[init], containers=[main],
                    security_context=client.V1PodSecurityContext(fs_group=1000, seccomp_profile=client.V1SeccompProfile(type="RuntimeDefault")),
                    volumes=[client.V1Volume(name=n, empty_dir=client.V1EmptyDirVolumeSource()) for n in ("home", "skills", "tmp")]))))
    created = BATCH.create_namespaced_job(JOBS_NS, job)
    try:
        repo_tok = gh_token([env["REPO"]], {"contents": "write", "pull_requests": "write", "metadata": "read"})
        skills_tok = gh_token([SKILLS_REPO], {"contents": "read", "metadata": "read"})
        owner = client.V1OwnerReference(api_version="batch/v1", kind="Job", name=name,
                                        uid=created.metadata.uid, block_owner_deletion=True)
        CORE.create_namespaced_secret(JOBS_NS, client.V1Secret(
            metadata=client.V1ObjectMeta(name=f"{name}-gh", labels=labels, owner_references=[owner]),
            string_data={"repo": repo_tok, "skills": skills_tok}))
        BATCH.patch_namespaced_job(name, JOBS_NS, {"spec": {"suspend": False}})
    except Exception as e:
        BATCH.delete_namespaced_job(name, JOBS_NS, propagation_policy="Background")
        print(f"job {name} aborted: {e}")
        return False
    db().execute("INSERT INTO jobs(name,project,kind,task,state,created) VALUES(?,?,?,?,?,?)",
                 (name, pid, kind, task["id"] if task else None, "running", int(time.time())))
    return True


def job_result(name):
    pods = CORE.list_namespaced_pod(JOBS_NS, label_selector=f"job-name={name}").items
    for pod in pods:
        try:
            log = CORE.read_namespaced_pod_log(pod.metadata.name, JOBS_NS, container="worker", tail_lines=400)
        except ApiException:
            continue
        for line in reversed(log.splitlines()):
            if line.startswith("AGENT_RESULT "):
                try:
                    return json.loads(line[len("AGENT_RESULT "):])
                except json.JSONDecodeError:
                    break
    return {"status": "error", "error": "no AGENT_RESULT line in the worker log"}


# ---------- state machine ----------
def handle_result(j, res):
    p = project(j["project"])
    root = p["thread_root"]
    if res.get("status") != "ok":
        set_project(p["id"], state="blocked", notes=res.get("error", "")[:500])
        post(f"{p['id']} blocked in {j['kind']}: {res.get('error', 'unknown error')[:300]}\n"
             f"Reply `retry {p['id']}` when it is fixed.", root)
        return
    today = now().date().isoformat()
    if j["kind"] == "research":
        r = sched().get("research", {})
        passes, first = p["passes"] + 1, p["first_day"] or today
        set_project(p["id"], passes=passes, first_day=first, last_day=today,
                    sources=int(res.get("sources", 0)), summary=res.get("summary", ""))
        p = project(p["id"])
        days = (dt.date.fromisoformat(today) - dt.date.fromisoformat(first)).days + 1
        if p["sources"] >= r.get("min_sources", 50) and passes >= r.get("min_passes", 2) \
                and days >= r.get("min_calendar_days", 2):
            set_project(p["id"], state="research_ready")
            post(f"{p['id']} research done: {p['sources']} sources over {passes} passes.\n"
                 f"{p['summary'][:900]}\nFull catalog: {res.get('pr_url', '')}\nPlanning next.", root)
        else:
            set_project(p["id"], state="research_waiting")
    elif j["kind"] == "plan":
        tasks = res.get("tasks") or []
        db().execute("DELETE FROM tasks WHERE project=? AND state='pending'", (p["id"],))
        for i, t in enumerate(tasks, 1):
            db().execute("INSERT INTO tasks(project,seq,spec) VALUES(?,?,?)", (p["id"], i, json.dumps(t)))
        set_project(p["id"], state="awaiting_approval", plan=res.get("plan", ""))
        lines = "\n".join(f"{i}. {t.get('title', '')}" for i, t in enumerate(tasks, 1))
        needs_repo = "" if p["repo"] else f"\nThis needs a repo. Create it, then reply `repo {p['id']} owner/name`."
        post(f"{p['id']} plan ready for your approval: {p['title']}\n{lines}\nPlan: {res.get('pr_url', '')}"
             f"{needs_repo}\nReply `approve {p['id']}` to start, or `revise {p['id']} <notes>`.", root)
        notify(f"{p['id']} needs approval", f"Plan ready: {p['title']}")
    else:
        db().execute("UPDATE tasks SET state='pr_open', pr_url=? WHERE id=?", (res.get("pr_url", ""), j["task"]))
        left = db().execute("SELECT COUNT(*) c FROM tasks WHERE project=? AND state='pending'", (p["id"],)).fetchone()["c"]
        if left == 0:
            prs = [r["pr_url"] for r in db().execute("SELECT pr_url FROM tasks WHERE project=? ORDER BY seq", (p["id"],))]
            set_project(p["id"], state="done")
            post(f"{p['id']} done: {len(prs)} draft PRs ready for your review.\n" + "\n".join(prs), root)


def watch_jobs():
    for j in db().execute("SELECT * FROM jobs WHERE state='running'").fetchall():
        try:
            st = BATCH.read_namespaced_job_status(j["name"], JOBS_NS).status
        except ApiException as e:
            if e.status == 404:
                db().execute("UPDATE jobs SET state='lost' WHERE name=?", (j["name"],))
            continue
        if st.succeeded or st.failed:
            res = job_result(j["name"])
            if st.failed and res.get("status") == "ok":
                res = {"status": "error", "error": "job failed (deadline or crash)"}
            db().execute("UPDATE jobs SET state=?, result=? WHERE name=?",
                         ("done" if res.get("status") == "ok" else "failed", json.dumps(res)[:4000], j["name"]))
            handle_result(j, res)


def dispatch():
    if kv("paused") == "1":
        return
    today = now().date().isoformat()
    per_lane = int(sched().get("lanes", {}).get("max_running_per_lane", 1))
    running = [project(r["project"]) for r in db().execute("SELECT project FROM jobs WHERE state='running'")]
    busy = {p["id"] for p in running if p}
    lane_load = {}
    for p in running:
        if p:
            lane_load[lane_of(p)] = lane_load.get(lane_of(p), 0) + 1
    candidates = db().execute("SELECT * FROM projects WHERE state IN "
                              "('approved','research_ready','new','research_waiting') ORDER BY created").fetchall()
    # Fairness: the lane that started a Job most recently goes to the back of the line.
    last = kv("last_lane", "")
    candidates = sorted(candidates, key=lambda p: lane_of(p) == last)
    for p in candidates:
        lane = lane_of(p)
        if p["id"] in busy or lane_load.get(lane, 0) >= per_lane:
            continue
        started = False
        if p["state"] == "approved":
            t = db().execute("SELECT * FROM tasks WHERE project=? AND state='pending' ORDER BY seq LIMIT 1",
                             (p["id"],)).fetchone()
            if t and create_job(p, "build", t):
                db().execute("UPDATE tasks SET state='running' WHERE id=?", (t["id"],))
                started = True
        elif p["state"] == "research_ready":
            if create_job(p, "plan"):
                set_project(p["id"], state="planning")
                started = True
        elif p["state"] == "new" or (p["state"] == "research_waiting" and p["last_day"] != today) \
                or (p["state"] == "research_waiting" and p["passes"] >= 2):
            if create_job(p, "research"):
                set_project(p["id"], state="researching")
                started = True
        if started:
            lane_load[lane] = lane_load.get(lane, 0) + 1
            busy.add(p["id"])
            kv_set("last_lane", lane)


def digest():
    s = sched()
    n = now()
    if n.strftime("%H:%M") < s.get("digest_time", "07:30") or kv("digest_day") == n.date().isoformat():
        return
    kv_set("digest_day", n.date().isoformat())
    rows = db().execute("SELECT id,title,state FROM projects WHERE changed=1 ORDER BY id").fetchall()
    if rows:
        post("Morning digest:\n" + "\n".join(f"- {r['id']} {r['title']}: {r['state'].replace('_', ' ')}" for r in rows))
        db().execute("UPDATE projects SET changed=0")


# ---------- commands ----------
def new_project(text, sender):
    m_repo = re.search(r"(?im)^\s*repo:\s*([\w.-]+/[\w.-]+)\s*$", text)
    m_title = re.search(r"(?im)^\s*title:\s*(.+)$", text)
    idea = re.sub(r"(?im)^\s*(repo|title):.*$", "", text).split("idea:", 1)[-1].strip()
    n = db().execute("SELECT COUNT(*) c FROM projects").fetchone()["c"] + 1
    pid = f"P{n:04d}"
    title = (m_title.group(1).strip() if m_title else idea.splitlines()[0])[:70]
    root = post(f"{pid} received: {title}\nResearch starts at the next allowed window. "
                f"I will post here when research and the plan are ready.")
    t = int(time.time())
    db().execute("INSERT INTO projects(id,title,idea,repo,state,thread_root,created,updated,changed) "
                 "VALUES(?,?,?,?,?,?,?,?,1)", (pid, title, idea, m_repo.group(1) if m_repo else None, "new", root, t, t))


def status_text(pid=None):
    rows = [project(pid)] if pid else db().execute(
        "SELECT * FROM projects WHERE state!='done' ORDER BY id").fetchall()
    rows = [r for r in rows if r]
    if not rows:
        return "No open projects."
    out = [f"{r['id']} {r['title']}: {r['state'].replace('_', ' ')}"
           + (f" ({r['sources']} sources, {r['passes']} passes)" if r["passes"] else "") for r in rows]
    flags = []
    if kv("paused") == "1":
        flags.append("paused")
    if float(kv("overnight_until", 0)) > time.time():
        flags.append("overnight on")
    return "\n".join(out) + (f"\nMode: {', '.join(flags)}" if flags else "")


def stop_all():
    kv_set("paused", "1")
    BATCH.delete_collection_namespaced_job(JOBS_NS, label_selector="app.kubernetes.io/managed-by=chief-of-staff",
                                           propagation_policy="Background")
    db().execute("UPDATE jobs SET state='killed' WHERE state='running'")
    db().execute("UPDATE tasks SET state='pending' WHERE state='running'")


def handle(ev):
    who = (ev.get("pubkey") or "").lower()
    text = (ev.get("content") or "").strip()
    low = text.lower()
    allowed = {k for k in (OWNER, BRIDGE) if k}
    if not who or who not in allowed or not text:
        return
    if "idea:" in low:
        return new_project(text, who)
    m = re.match(r"^\s*(?:@?chief\S*\s+)?(status|approve|reject|revise|retry|repo|skip research|pause|resume|stop all|overnight on|overnight off)\b\s*(p\d{4})?\s*(.*)$", low, re.S)
    if not m:
        return
    cmd, pid, rest = m.group(1), (m.group(2) or "").upper(), text[m.end(2):].strip() if m.group(2) else ""
    if cmd == "status":
        return post(status_text(pid or None), ev.get("id"))
    if who != OWNER:
        return  # only Bryan can steer
    p = project(pid) if pid else None
    if cmd in ("approve", "reject", "revise", "retry", "repo", "skip research") and not p:
        return post(f"I don't know project {pid or '(none given)'}.", ev.get("id"))
    if cmd == "approve" and p["state"] == "awaiting_approval":
        if not p["repo"]:
            return post(f"{pid} needs a repo first: reply `repo {pid} owner/name`.", p["thread_root"])
        set_project(pid, state="approved")
        post(f"{pid} approved. Building at the next allowed window.", p["thread_root"])
    elif cmd == "reject":
        set_project(pid, state="rejected", notes=rest[:500])
        post(f"{pid} closed.", p["thread_root"])
    elif cmd == "revise":
        set_project(pid, state="research_ready", idea=p["idea"] + "\n\nBryan's revision notes:\n" + rest)
        post(f"{pid} replanning with your notes.", p["thread_root"])
    elif cmd == "retry":
        last = db().execute("SELECT kind FROM jobs WHERE project=? ORDER BY created DESC, rowid DESC LIMIT 1", (pid,)).fetchone()
        back = {"research": "research_waiting", "plan": "research_ready", "build": "approved"}
        db().execute("UPDATE tasks SET state='pending' WHERE project=? AND state='running'", (pid,))
        set_project(pid, state=back.get(last["kind"] if last else "", "new"), last_day="")
        post(f"{pid} retrying.", p["thread_root"])
    elif cmd == "repo":
        repo = re.search(r"([\w.-]+/[\w.-]+)", rest)
        if repo:
            set_project(pid, repo=repo.group(1))
            post(f"{pid} will use {repo.group(1)}. Make sure the GitHub App is installed on it.", p["thread_root"])
    elif cmd == "skip research":
        # For small fixes and pipeline tests only. New apps and projects always get the full research pass.
        if p["state"] in ("new", "research_waiting", "researching"):
            set_project(pid, state="research_ready")
            post(f"{pid} research skipped at your request. Planning next.", p["thread_root"])
    elif cmd == "pause":
        kv_set("paused", "1")
        post("Paused. Running jobs finish; nothing new starts. Reply `resume` to continue.", ev.get("id"))
    elif cmd == "resume":
        kv_set("paused", "0")
        post("Resumed.", ev.get("id"))
    elif cmd == "stop all":
        stop_all()
        post("Stopped: all agent jobs deleted and the queue is paused. Reply `resume` to continue.", ev.get("id"))
    elif cmd == "overnight on":
        n = now()
        qend = dt.time.fromisoformat(sched().get("quiet_hours", {}).get("end", "07:00"))
        end = n.replace(hour=qend.hour, minute=qend.minute, second=0, microsecond=0)
        if end <= n:
            end += dt.timedelta(days=1)  # tonight's quiet window ends tomorrow morning
        kv_set("overnight_until", end.timestamp())
        post(f"Overnight mode on until {end.strftime('%a %H:%M')}. Heavy GPU jobs can run in quiet hours.", ev.get("id"))
    elif cmd == "overnight off":
        kv_set("overnight_until", 0)
        post("Overnight mode off.", ev.get("id"))


def main():
    for var in ("PROJECTS_CHANNEL_ID", "OWNER_PUBKEY_HEX", "WORKER_IMAGE", "GITHUB_APP_ID", "GITHUB_APP_INSTALLATION_ID"):
        if not E(var):
            raise SystemExit(f"chief: {var} is required")
    if E("PAUSED", "false").lower() == "true":
        kv_set("paused", "1")
    print(f"chief: watching channel {CHANNEL}, jobs in {JOBS_NS}, worker {WORKER_IMAGE}")
    while True:
        try:
            for ev in read_new():
                handle(ev)
            watch_jobs()
            dispatch()
            digest()
        except Exception as e:  # keep the loop alive; one bad tick must not kill the chief
            print(f"chief tick error: {e}")
        time.sleep(POLL)


if __name__ == "__main__":
    main()
