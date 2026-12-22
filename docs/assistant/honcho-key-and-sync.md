# Honcho key and chat sync

**Status:** Runbook, 2026-12-22. Checked against Honcho's repo
(`plastic-labs/honcho`, v3.9.0, last commit 2026-12-21) and the Nexus Flutter
app on `bryanwills/OpenJarvis` `main` (commit `f66e2a0`, 2026-12-21).
**Part of:** [Nexus merge plan](index.md).

You asked how to generate the JWT the Mac app's settings ask for, so chat
history saves to Honcho and shows up on every device. Short answer: the token
is easy to mint, but the app never uses it yet. This page covers both.

---

## What's going on

| Finding | Evidence |
|---|---|
| The JWT field is saved but never used | `HonchoClient` is defined in `app/lib/services/honcho_client.dart` and referenced nowhere else. `settings_service.dart` stores `honcho_jwt`; nothing reads it back for syncing. |
| Session create sends the wrong field | The app posts `{"name": ...}`. Honcho's `SessionCreate` requires `id` (letters, digits, `_`, `-` only). |
| Message create sends the wrong shape | The app posts `{"sender", "content"}`. Honcho wants `{"messages": [{"peer_id": "...", "content": "..."}]}` (1 to 100 per call). |
| Reading messages maps the wrong field | Honcho returns `peer_id`, not `sender`. |
| Auth is currently off | `stacks/honcho/config.toml` has `USE_AUTH = false`. With auth off, the JWT box can stay empty. |
| A mint script already exists | `scripts/ai-nuc/honcho-mint-hermes-key.sh` turns auth on and mints Hermes's key. It calls Honcho's own `scripts/generate_jwt.py`, whose flags (`--workspace`, `--peer`, `--expires`, `--print-only`) match the current repo. |

---

## Step 1. Find where Honcho runs and whether auth is on

Run on your MacBook Pro (Tailscale up):

```bash
# Which host answers? (repo says ai-nuc; you remembered netcup)
curl -s -m 3 http://100.73.71.29:8000/health; echo "  <- ai-nuc"
curl -s -m 3 http://netcup-gateway.taild5c0d3.ts.net:8000/health; echo "  <- netcup"

# Deployed Honcho version (use whichever host answered)
HONCHO=http://100.73.71.29:8000
curl -s -m 5 "$HONCHO/openapi.json" | python3 -c 'import sys,json; print(json.load(sys.stdin)["info"]["version"])'

# Is auth on? 200 = off, 401 = on
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$HONCHO/v3/workspaces/hermes/sessions/list" \
  -H 'Content-Type: application/json' -d '{}'
```

What it means:

- Only one host answers: that is Honcho. If it is netcup, tell me and I'll
  update this repo's `stacks/honcho/README.md` and `PROJECT_STATE.md` on a
  `claude/` branch.
- Version is older than 3.x: upgrade before syncing; the `/v3` paths below
  won't exist.
- `200`: auth is off. Sync works with no JWT. Step 2 is optional but
  recommended, because anyone on your tailnet can read your memory today.

---

## Step 2. Turn on auth and mint the keys

Order matters: Hermes needs its key before auth turns on, or Hermes memory
stops working.

### 2a. Hermes key and auth on (existing script)

On the Honcho host (ai-nuc shown; same commands on netcup if Honcho lives there):

```bash
ssh bryanwills@ai-nuc.taild5c0d3.ts.net
cd ~/office-plan && git pull
bash scripts/ai-nuc/honcho-mint-hermes-key.sh
```

It writes `AUTH_USE_AUTH=true` and `AUTH_JWT_SECRET` into
`/opt/stacks/honcho/.env` (environment beats `config.toml` in Honcho's
settings order), restarts `api` and `deriver`, and saves Hermes's token to
`/opt/stacks/honcho/.hermes-jwt`.

Put that token in Hermes (on the Mac):

```bash
ssh bryanwills@ai-nuc.taild5c0d3.ts.net 'cat /opt/stacks/honcho/.hermes-jwt' | pbcopy
# then paste into Hermes > Honcho > API key
```

### 2b. Key for the Nexus app

Still on the Honcho host:

```bash
cd /opt/stacks/honcho
docker compose exec -T api /app/.venv/bin/python scripts/generate_jwt.py \
  --workspace hermes --expires 1y --print-only > /opt/stacks/honcho/.nexus-app-jwt
chmod 600 /opt/stacks/honcho/.nexus-app-jwt
```

- `--workspace hermes` matches the app's default workspace. A workspace key
  can write as any peer in that workspace (you and the assistant), which the
  app needs. A `--peer` key would not be enough.
- `--expires 1y`: mint a new one next December. Leave it off for no expiry.

Copy it to the Mac clipboard and paste into the app's Settings > Honcho Sync >
JWT Token:

```bash
ssh bryanwills@ai-nuc.taild5c0d3.ts.net 'cat /opt/stacks/honcho/.nexus-app-jwt' | pbcopy
```

If `cat` says permission denied, prefix it with `sudo`. Never commit
`.hermes-jwt`, `.nexus-app-jwt` or `.env`.

### 2c. Verify

```bash
TOKEN="$(pbpaste)"
curl -s -o /dev/null -w '%{http_code}\n' -X POST "$HONCHO/v3/workspaces/hermes/sessions/list" \
  -H 'Content-Type: application/json' -H "Authorization: Bearer $TOKEN" -d '{}'
# expect 200 with the token, 401 without it
```

**Admin key (only if you need it):** Honcho also has an admin-only
`POST /v3/keys` endpoint and `generate_jwt.py --admin`. An admin token has
full access and no expiry; keep it on the server only.

---

## Step 3. Make the current Flutter app actually sync (stopgap)

Untested here (no Flutter toolchain in this environment). Build on the Mac.
These go on a `claude/` branch of the fork when you say so; shown in full so
you can paste them yourself.

### `NexusAssistant/app/lib/services/honcho_client.dart` (full replacement)

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/chat_message.dart';

/// Minimal Honcho v3 client for chat history sync.
/// Matches plastic-labs/honcho v3.9.0 request shapes.
class HonchoClient {
  final String baseUrl;
  final String workspaceId;
  final String userPeer;
  final String assistantPeer;
  final String? jwt;

  static final RegExp _idPattern = RegExp(r'^[a-zA-Z0-9_-]+$');

  HonchoClient({
    this.baseUrl = 'http://100.73.71.29:8000',
    this.workspaceId = 'hermes',
    this.userPeer = 'bryan',
    this.assistantPeer = 'nexus',
    this.jwt,
  });

  Map<String, String> _headers() {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (jwt != null && jwt!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $jwt';
    }
    return headers;
  }

  Uri _u(String path) => Uri.parse('$baseUrl$path');

  void _check(http.Response r, String what) {
    if (r.statusCode < 200 || r.statusCode >= 300) {
      throw Exception('Honcho $what failed (${r.statusCode}): ${r.body}');
    }
  }

  /// Get or create the workspace.
  Future<void> ensureWorkspace() async {
    final r = await http.post(_u('/v3/workspaces'),
        headers: _headers(), body: jsonEncode({'id': workspaceId}));
    _check(r, 'workspace');
  }

  /// Get or create a session. [sessionId] must match ^[a-zA-Z0-9_-]+$.
  /// The chat title goes in metadata because ids cannot hold spaces.
  Future<void> ensureSession(String sessionId, {String? title}) async {
    if (!_idPattern.hasMatch(sessionId)) {
      throw ArgumentError('Invalid Honcho session id: $sessionId');
    }
    final r = await http.post(
      _u('/v3/workspaces/$workspaceId/sessions'),
      headers: _headers(),
      body: jsonEncode({
        'id': sessionId,
        'metadata': {'title': title ?? 'New Chat', 'source': 'nexus-app'},
        'peers': {userPeer: {}, assistantPeer: {}},
      }),
    );
    _check(r, 'session');
  }

  /// Add one or more messages (max 100 per call).
  Future<void> addMessages(String sessionId, List<ChatMessage> messages) async {
    final batch = messages
        .where((m) => m.content.isNotEmpty && m.role != MessageRole.system)
        .map((m) => {
              'peer_id':
                  m.role == MessageRole.user ? userPeer : assistantPeer,
              'content': m.content,
              'created_at': m.timestamp.toUtc().toIso8601String(),
              'metadata': {'local_id': m.id},
            })
        .toList();
    for (var i = 0; i < batch.length; i += 100) {
      final chunk = batch.sublist(i, i + 100 > batch.length ? batch.length : i + 100);
      final r = await http.post(
        _u('/v3/workspaces/$workspaceId/sessions/$sessionId/messages'),
        headers: _headers(),
        body: jsonEncode({'messages': chunk}),
      );
      _check(r, 'add messages');
    }
  }

  /// List sessions in the workspace (first page).
  Future<List<Map<String, dynamic>>> listSessions() async {
    final r = await http.post(_u('/v3/workspaces/$workspaceId/sessions/list'),
        headers: _headers(), body: jsonEncode({}));
    _check(r, 'list sessions');
    final body = jsonDecode(r.body) as Map<String, dynamic>;
    return List<Map<String, dynamic>>.from(body['items'] ?? []);
  }

  /// List messages in a session (first page), oldest first.
  Future<List<ChatMessage>> listMessages(String sessionId) async {
    final r = await http.post(
      _u('/v3/workspaces/$workspaceId/sessions/$sessionId/messages/list'),
      headers: _headers(),
      body: jsonEncode({}),
    );
    _check(r, 'list messages');
    final body = jsonDecode(r.body) as Map<String, dynamic>;
    final items = List<Map<String, dynamic>>.from(body['items'] ?? []);
    return items.map((m) {
      final meta = (m['metadata'] as Map?) ?? {};
      return ChatMessage.fromJson({
        'id': (meta['local_id'] ?? m['id']).toString(),
        'role': m['peer_id'] == userPeer ? 'user' : 'assistant',
        'content': m['content'] ?? '',
        'timestamp': m['created_at'],
      });
    }).toList();
  }
}
```

### `NexusAssistant/app/lib/services/honcho_sync.dart` (new file)

```dart
import 'package:flutter/foundation.dart';
import '../models/chat_message.dart';
import 'honcho_client.dart';
import 'settings_service.dart';

/// Fire-and-forget mirror of local chats into Honcho.
/// Sync is on when a Honcho URL is reachable; the JWT is optional while
/// Honcho auth is off.
class HonchoSync {
  static final HonchoSync _instance = HonchoSync._internal();
  factory HonchoSync() => _instance;
  HonchoSync._internal();

  bool _workspaceReady = false;
  final Set<String> _readySessions = {};

  Future<HonchoClient> _client() async {
    final jwt = await SettingsService().honchoJwt;
    return HonchoClient(jwt: jwt);
  }

  Future<void> push(String chatId, List<ChatMessage> messages,
      {String? title}) async {
    try {
      final c = await _client();
      if (!_workspaceReady) {
        await c.ensureWorkspace();
        _workspaceReady = true;
      }
      if (!_readySessions.contains(chatId)) {
        await c.ensureSession(chatId, title: title);
        _readySessions.add(chatId);
      }
      await c.addMessages(chatId, messages);
    } catch (e) {
      debugPrint('Honcho sync skipped: $e');
    }
  }

  Future<List<ChatMessage>> pull(String chatId) async {
    try {
      final c = await _client();
      return await c.listMessages(chatId);
    } catch (e) {
      debugPrint('Honcho pull skipped: $e');
      return [];
    }
  }
}
```

### Wiring in `chat_session.dart`

Three small changes in `NexusAssistant/app/lib/services/chat_session.dart`:

1. Add the import at the top:

    ```dart
    import 'honcho_sync.dart';
    ```

2. In `load()`, fall back to Honcho when this device has no local copy:

    ```dart
    Future<void> load() async {
      try {
        _messages = await _history.loadMessages(chatId);
        if (_messages.isEmpty) {
          _messages = await HonchoSync().pull(chatId);
        }
        notifyListeners();
      } catch (e) {
        debugPrint('Error loading chat: $e');
      }
    }
    ```

3. In `send()`, right after the assistant message is saved locally (the
   `await _history.saveMessage(chatId, _messages.last);` inside the success
   path), push the turn:

    ```dart
    HonchoSync().push(
      chatId,
      [userMsg, _messages.last],
      title: _generateTitle(),
    );
    ```

Limits of the stopgap: the chat list on a second device only shows chats it
already knows. Listing remote chats needs a small change to
`chat_list_screen.dart` (merge `HonchoSync`'s `listSessions()` into the list).
The merged app replaces all of this with server-owned history (below), so
keep the stopgap small.

---

## Step 4. The real design (merged app)

```
 phone / Mac / work PC ──(Nexus API key)──► nexus-core on ai-nuc
                                              ├─ Postgres: chats, messages (source of truth)
                                              ├─ event stream: SSE /v1/events (new message, title change)
                                              └─ HonchoMemory backend ──(server-held JWT)──► Honcho
```

- **Source of truth:** the brain server's Postgres. OpenJarvis stores sessions
  in SQLite today (`server/session_store.py`); move that store to Postgres
  so a second process and backups are easy.
- **Live sync:** every client keeps one event stream open. A message typed on
  the phone is written once, then pushed to the Mac. Offline phone: queue
  locally, send on reconnect; messages are append-only, so conflicts are rare
  (order by server timestamp).
- **Memory:** a `HonchoMemory` class registered in OpenJarvis's
  `MemoryRegistry` writes each message to Honcho and answers memory searches
  through Honcho's context and dialectic endpoints. Hermes keeps reading the
  same workspace, so Nexus and Hermes share what they know about you.
- **Keys:** clients hold one Nexus API key (OpenJarvis already supports
  `OPENJARVIS_API_KEY` bearer auth). The Honcho JWT lives only in the server's
  `.env`. No more pasting tokens into each device.

### Why Honcho stays

| Option | License | Self-host needs | Fit for you |
|---|---|---|---|
| **Honcho** | AGPL-3.0 (checked in its `LICENSE`), run as a separate service | Postgres + pgvector, Redis; already running with local embeddings | Already deployed, Hermes uses it, user-modeling ("what Bryan is like") is its core feature. Very active (v3.9.0, Dec 21). |
| Mem0 | Apache-2.0 | Vector DB in production; easiest path is the hosted service | Big community, but a migration for no new ability here. |
| Letta | Apache-2.0 | Its own server | A whole agent runtime; overlaps OpenJarvis agents. |
| Graphiti | Apache-2.0 | Neo4j or FalkorDB | Strong on facts that change over time; adds a graph DB to run. Zep's self-hosted Community Edition is deprecated. |
| Postgres + pgvector only | PostgreSQL / open | Postgres | Simplest storage, but you'd rebuild the reasoning Honcho already does. |

Recommendation: stay on Honcho, put chat history in the brain server, and
revisit only if Honcho's local-model quality disappoints in phase 2.

**License note:** Honcho is AGPL-3.0. The common reading is that calling an
unmodified Honcho over its HTTP API does not put your app under AGPL. If you
change Honcho's own code and let other people use that server (the product
case), you owe them that changed Honcho source. Keep Honcho unmodified and
separate, and decide this properly before Nexus ships to anyone else.
