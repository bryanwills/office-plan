"""Offline test of chief.py with Kubernetes, Buzz and GitHub stubbed out.
Run from images/buzz-agent-runner: python3 test_chief.py  (needs PyYAML and PyJWT)."""
import sys, types, json, os, importlib, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(tempfile.mkdtemp())
# --- stub kubernetes ---
k = types.ModuleType("kubernetes"); c = types.ModuleType("kubernetes.client"); cfg = types.ModuleType("kubernetes.config")
rest = types.ModuleType("kubernetes.client.rest")
class ApiException(Exception):
    def __init__(self, status=500): self.status = status
rest.ApiException = ApiException
class Obj:
    def __init__(self, *a, **kw): self.__dict__.update(kw)
for n in ["V1Job","V1ObjectMeta","V1JobSpec","V1PodTemplateSpec","V1PodSpec","V1Container","V1EnvVar","V1EnvVarSource",
          "V1SecretKeySelector","V1VolumeMount","V1Volume","V1EmptyDirVolumeSource","V1ResourceRequirements","V1SecurityContext",
          "V1Capabilities","V1PodSecurityContext","V1SeccompProfile","V1OwnerReference","V1Secret"]:
    setattr(c, n, Obj)
JOBS = {}
class Batch:
    def create_namespaced_job(self, ns, job): JOBS[job.metadata.name] = {"succeeded":0,"failed":0}; return Obj(metadata=Obj(uid="u1"))
    def patch_namespaced_job(self, *a): pass
    def delete_namespaced_job(self, *a, **k): pass
    def delete_collection_namespaced_job(self, *a, **k): JOBS.clear()
    def read_namespaced_job_status(self, name, ns):
        if name not in JOBS: raise ApiException(404)
        return Obj(status=Obj(succeeded=JOBS[name]["succeeded"], failed=JOBS[name]["failed"]))
RESULTS = {}
class Core:
    def create_namespaced_secret(self, *a): pass
    def list_namespaced_pod(self, ns, label_selector): return Obj(items=[Obj(metadata=Obj(name=label_selector.split("=")[1]))])
    def read_namespaced_pod_log(self, pod, ns, container, tail_lines): return "x\nAGENT_RESULT " + json.dumps(RESULTS[pod])
c.BatchV1Api = Batch; c.CoreV1Api = Core
cfg.load_incluster_config = lambda: None
k.client = c; k.config = cfg
sys.modules.update({"kubernetes":k,"kubernetes.client":c,"kubernetes.config":cfg,"kubernetes.client.rest":rest})
os.environ.update(PROJECTS_CHANNEL_ID="chan", OWNER_PUBKEY_HEX="aa"*32, BRIDGE_PUBKEY_HEX="", WORKER_IMAGE="img",
                  GITHUB_APP_ID="1", GITHUB_APP_INSTALLATION_ID="2", SCHEDULE_FILE="sched.yaml", CHIEF_DB="./t.db")
import yaml
s = yaml.safe_load(open(next(p for p in (os.path.join(HERE, "../../gitops/buzz-agents/configmap-chief.yaml"),) if os.path.exists(p))))["data"]["schedule.yaml"]
d = yaml.safe_load(s); d["quiet_hours"]["enabled"] = False
open("sched.yaml","w").write(yaml.safe_dump(d))
if os.path.exists("t.db"): os.remove("t.db")
sys.path.insert(0, HERE)
import chief
POSTS = []
chief.post = lambda text, reply_to=None: (POSTS.append(text), f"ev{len(POSTS)}")[1]
chief.gh_token = lambda repos, perms: "tok"
O = "aa"*32
def say(t, who=O): chief.handle({"pubkey": who, "content": t, "id": "m"})
def finish(kind_prefix, res):
    for n in list(JOBS):
        if n.startswith(kind_prefix) and not JOBS[n]["succeeded"]:
            RESULTS[n] = res; JOBS[n]["succeeded"] = 1
    chief.watch_jobs(); chief.dispatch()
say("hello"); assert not POSTS
say("random person idea: x", who="bb"*32); assert not POSTS
say("idea: A tiny date CLI\nrepo: bryanwills/agent-sandbox")
assert "P0001 received" in POSTS[-1], POSTS
chief.dispatch(); assert any(n.startswith("research-p0001") for n in JOBS), JOBS
finish("research", {"status":"ok","sources":30,"summary":"s1","pr_url":"u"})
p = chief.project("P0001"); print("after pass1", p["state"], p["passes"], p["sources"])
assert p["state"] == "research_waiting"
# same day: no new pass
assert sum(1 for n in JOBS if n.startswith("research")) == 1
# simulate next day
chief.db().execute("UPDATE projects SET first_day=date(first_day,'-1 day'), last_day=date(last_day,'-1 day')")
chief.dispatch(); assert sum(1 for n in JOBS if n.startswith("research")) == 2
finish("research", {"status":"ok","sources":55,"summary":"s2","pr_url":"u"})
p = chief.project("P0001"); print("after pass2", p["state"]); assert p["state"] in ("research_ready","planning")
assert any(n.startswith("plan-") for n in JOBS)
finish("plan", {"status":"ok","tasks":[{"title":"Add CLI"},{"title":"Add tests"}],"plan":"PLAN","pr_url":"pu"})
assert "plan ready" in POSTS[-1]; print(POSTS[-1])
say("approve P0002"); assert "don't know" in POSTS[-1]
say("approve p0001"); assert chief.project("P0001")["state"] == "approved"
chief.dispatch(); assert any(n.startswith("build-") for n in JOBS)
finish("build", {"status":"ok","pr_url":"pr1"})
finish("build", {"status":"ok","pr_url":"pr2"})
assert chief.project("P0001")["state"] == "done", chief.project("P0001")["state"]; print(POSTS[-1])
say("status"); print(POSTS[-1])
say("idea: second\n"); chief.dispatch()
say("stop all"); assert chief.kv("paused") == "1" and not JOBS
say("resume"); say("skip research P0002"); assert chief.project("P0002")["state"] == "research_ready"
say("overnight on"); print(POSTS[-1])
# failure path
chief.dispatch(); finish("plan", {"status":"error","error":"ollama down"}); print(POSTS[-1]); assert chief.project("P0002")["state"]=="blocked"
say("retry P0002"); print(chief.project("P0002")["state"])

# --- lanes: Nexus and MealForge run in parallel; a second Nexus idea waits for the Nexus lane ---
say("resume")
for pid in ("P0001", "P0002"):
    chief.db().execute("UPDATE projects SET state='done' WHERE id=?", (pid,))
chief.db().execute("UPDATE jobs SET state='done' WHERE state='running'")
JOBS.clear()
say("idea: nexus voice fix\nrepo: bryanwills/NexusAssistant")
say("idea: mealforge pantry\nrepo: bryanwills/mealforge")
say("idea: nexus second idea\nrepo: bryanwills/nexusassistant")
chief.dispatch()
running = [r["project"] for r in chief.db().execute("SELECT project FROM jobs WHERE state='running'")]
print("lanes running:", running)
assert sorted(running) == ["P0003", "P0004"], running   # one per lane, P0005 waits behind P0003
assert chief.lane_of(chief.project("P0005")) == "nexus"
# --- quiet hours: enabled window blocks new heavy Jobs unless overnight is on ---
d = yaml.safe_load(open("sched.yaml")); d["quiet_hours"].update(enabled=True, start="00:00", end="23:59")
open("sched.yaml", "w").write(yaml.safe_dump(d))
say("overnight off")
assert chief.schedule_allows("build") == (False, "light")
say("overnight on"); assert chief.schedule_allows("build")[0] is True
print("ALL OK")
