"""Local web GUI for the NBA player comparison engine.

Run:      python3 gui.py
Open:     http://127.0.0.1:8000
Needs:    pip install flask
Put this file in the same folder as engine.py (the project root).
"""
import os

from flask import Flask, jsonify, request

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # so data/players_clean.csv resolves

from engine import FEATURES, build_table, load_players, scale_features, top_k_heap

# ---------------------------------------------------------------- load once
df = load_players()
scaled = scale_features(df)

# Every player-season as (key, scaled vector): the pool the search runs over.
vectors = [(k, tuple(float(x) for x in row))
           for k, row in zip(scaled["key"], scaled[FEATURES].to_numpy())]

table = build_table(vectors)  # key -> scaled 10-tuple, stored in YOUR HashTable

# "Same player" = same player_id if the data has one, otherwise the same name.
id_col = "player_id" if "player_id" in df.columns else "player"
owner = dict(zip(df["key"], df[id_col]))

# The 10 real (unscaled) stats to display for each key.
raw = {k: [round(float(x), 3) for x in row]
       for k, row in zip(df["key"], df[FEATURES].to_numpy())}

# key -> (name, season, team), plus the lookups the dropdowns need.
label = {k: (p, int(s), t if isinstance(t, str) else "")
         for k, p, s, t in zip(df["key"], df["player"], df["season"], df["team"])}
key_of = {}      # (name, season) -> key
seasons_of = {}  # name -> sorted list of seasons
for k, (p, s, _team) in label.items():
    key_of[(p, s)] = k
    seasons_of.setdefault(p, []).append(s)
for p in seasons_of:
    seasons_of[p].sort()
players = sorted(seasons_of)

# --------------------------------------------------------------------- app
app = Flask(__name__)


def describe(key, distance=None):
    name, season, team = label[key]
    out = {"player": name, "season": season, "team": team, "values": raw[key]}
    if distance is not None:
        out["distance"] = round(distance, 4)
    return out


@app.get("/")
def index():
    return PAGE


@app.get("/api/players")
def api_players():
    return jsonify(players)


@app.get("/api/seasons")
def api_seasons():
    return jsonify(seasons_of.get(request.args.get("player", ""), []))


@app.get("/api/similar")
def api_similar():
    name = request.args.get("player", "")
    try:
        season = int(request.args.get("season", ""))
        k = int(request.args.get("k", ""))
    except ValueError:
        return jsonify(error="Season and K must be whole numbers."), 400
    if k < 1:
        return jsonify(error="K must be at least 1."), 400
    k = min(k, 200)

    key = key_of.get((name, season))
    if key is None:
        return jsonify(error=f"No {season} season found for '{name}'."), 404

    include_own = request.args.get("include_own") == "1"
    target_vec = table.get(key)  # the vector comes out of your HashTable
    # The selected season is always excluded (it would match itself at distance 0).
    # Unchecked: every other season of the same player is excluded too.
    candidates = [(c, v) for c, v in vectors
                  if c != key and (include_own or owner[c] != owner[key])]
    matches = top_k_heap(target_vec, candidates, k)
    return jsonify(
        features=list(FEATURES),
        target=describe(key),
        matches=[describe(c, d) for d, c in matches],
    )


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>NBA Player Similarity Engine</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 24px; color: #1a1a1a; }
  h1 { font-size: 20px; margin: 0 0 16px; }
  form { display: flex; flex-wrap: wrap; gap: 14px; align-items: end; margin-bottom: 14px; }
  label { display: flex; flex-direction: column; font-size: 12px; color: #555; gap: 4px; }
  label.check { flex-direction: row; align-items: center; gap: 6px; font-size: 14px; color: #1a1a1a; padding-bottom: 6px; }
  input[type=text], input[type=number], select { font-size: 14px; padding: 6px 8px; }
  input[type=text] { width: 230px; }
  input[type=number] { width: 70px; }
  button { font-size: 14px; padding: 7px 16px; cursor: pointer; }
  #status { min-height: 20px; margin-bottom: 8px; font-size: 14px; }
  #status.error { color: #b00020; }
  .wrap { overflow-x: auto; }
  table { border-collapse: collapse; font-size: 13px; }
  th, td { padding: 6px 10px; border-bottom: 1px solid #e3e3e3; text-align: left; white-space: nowrap; }
  th { background: #f4f4f4; position: sticky; top: 0; }
  td.num { text-align: right; font-variant-numeric: tabular-nums; }
  tr.target td { background: #fff6d6; font-weight: 600; }
  #note { margin-top: 10px; font-size: 12px; color: #666; max-width: 760px; }
</style>
</head>
<body>
<h1>NBA Player Similarity</h1>

<form id="form">
  <label>Player
    <input type="text" id="player" list="players" autocomplete="off" placeholder="start typing a name" required>
    <datalist id="players"></datalist>
  </label>
  <label>Season
    <select id="season" required></select>
  </label>
  <label>K
    <input type="number" id="k" value="10" min="1" max="200" required>
  </label>
  <label class="check">
    <input type="checkbox" id="own"> Include other seasons of the same player
  </label>
  <button type="submit">Find matches</button>
</form>

<div id="status"></div>
<div class="wrap"><table><thead id="thead"></thead><tbody id="tbody"></tbody></table></div>
<div id="note" hidden>Distance is Euclidean distance on the 0-1 scaled stats (smaller = more similar).
The columns show the real, unscaled values. The highlighted row is the player you selected.</div>

<script>
const $ = id => document.getElementById(id);

function setStatus(msg, isError) {
  $('status').textContent = msg;
  $('status').className = isError ? 'error' : '';
}

function cell(tag, text, cls) {
  const c = document.createElement(tag);
  c.textContent = text;
  if (cls) c.className = cls;
  return c;
}

async function loadPlayers() {
  const names = await (await fetch('/api/players')).json();
  const list = $('players');
  names.forEach(n => { const o = document.createElement('option'); o.value = n; list.appendChild(o); });
}

async function loadSeasons() {
  const name = $('player').value;
  const seasons = await (await fetch('/api/seasons?player=' + encodeURIComponent(name))).json();
  const sel = $('season');
  sel.innerHTML = '';
  seasons.forEach(s => { const o = document.createElement('option'); o.value = s; o.textContent = s; sel.appendChild(o); });
  if (name && seasons.length === 0) setStatus("No player named '" + name + "' in the data.", true);
  else setStatus('');
}

function addRow(body, rank, p, dist, cls) {
  const tr = document.createElement('tr');
  if (cls) tr.className = cls;
  [rank, p.player, p.season, p.team, dist].forEach(v => tr.appendChild(cell('td', v)));
  p.values.forEach(v => tr.appendChild(cell('td', v, 'num')));
  body.appendChild(tr);
}

function render(data) {
  const head = $('thead'), body = $('tbody');
  head.innerHTML = ''; body.innerHTML = '';
  const hr = document.createElement('tr');
  ['#', 'Player', 'Season', 'Team', 'Distance', ...data.features].forEach(h => hr.appendChild(cell('th', h)));
  head.appendChild(hr);
  addRow(body, '', data.target, 'selected', 'target');
  data.matches.forEach((m, i) => addRow(body, i + 1, m, m.distance.toFixed(4)));
  $('note').hidden = false;
}

$('player').addEventListener('input', loadSeasons);

$('form').addEventListener('submit', async e => {
  e.preventDefault();
  const params = new URLSearchParams({
    player: $('player').value,
    season: $('season').value,
    k: $('k').value,
    include_own: $('own').checked ? '1' : '0',
  });
  setStatus('Searching...');
  try {
    const res = await fetch('/api/similar?' + params);
    const data = await res.json();
    if (!res.ok) { setStatus(data.error || 'Something went wrong.', true); return; }
    render(data);
    setStatus('Top ' + data.matches.length + ' matches for ' + data.target.player + ' (' + data.target.season + ')');
  } catch (err) {
    setStatus('Could not reach the server: ' + err, true);
  }
});

loadPlayers();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    # Port 8000, not 5000: macOS uses 5000 for AirPlay Receiver.
    app.run(host="127.0.0.1", port=8000, debug=False)