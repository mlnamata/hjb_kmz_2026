#!/usr/bin/env bash
# Provozní kontrola RPi (nebo jakéhokoli serveru s KMZ). Spusť kdykoli: bash deploy/rpi/doctor.sh
# Výstup: řádky PASS / WARN / FAIL / INFO + souhrn. Exit 1 pokud je aspoň jeden FAIL.
set -uo pipefail
cd "$(dirname "$0")/../.."
REPO=$(pwd); API=${KMZ_API:-http://localhost:8000}
P=0; W=0; F=0
pass() { echo "PASS  $*"; P=$((P+1)); }
warn() { echo "WARN  $*"; W=$((W+1)); }
fail() { echo "FAIL  $*"; F=$((F+1)); }
info() { echo "INFO  $*"; }
has_systemd() { [ "$(ps -p 1 -o comm= 2>/dev/null)" = "systemd" ]; }
svc() {  # svc <jméno> <povinná:1|0>
  if ! has_systemd; then info "$1: systemd neběží (kontejner?) – přeskočeno"; return; fi
  if ! systemctl list-unit-files "$1" --no-legend 2>/dev/null | grep -q "$1"; then
    [ "$2" = 1 ] && fail "$1 není nainstalovaná" || info "$1 není nainstalovaná (volitelná)"; return; fi
  local a e; a=$(systemctl is-active "$1" 2>/dev/null); e=$(systemctl is-enabled "$1" 2>/dev/null)
  if [ "$a" = active ] && [ "$e" = enabled ]; then pass "$1 active + enabled"; else
    [ "$2" = 1 ] && fail "$1: $a / $e (journalctl -u $1 -n 50)" || warn "$1: $a / $e"; fi
}

echo "== Systém"
ARCH=$(uname -m); [ "$ARCH" = aarch64 ] && pass "architektura $ARCH" || warn "architektura $ARCH (čekáno aarch64 – 64bit OS)"
PYV=$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null || echo 0)
python3 -c 'import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)' 2>/dev/null && pass "python $PYV" || fail "python $PYV (potřeba ≥ 3.11)"
FREE=$(df -Pm "$REPO" | awk 'NR==2{print $4}'); [ "${FREE:-0}" -ge 1500 ] && pass "volné místo ${FREE} MB" || warn "volné místo jen ${FREE} MB"
MEM=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); [ "${MEM:-0}" -ge 300 ] && pass "volná RAM ${MEM} MB" || warn "volná RAM jen ${MEM} MB"
if command -v vcgencmd >/dev/null; then T=$(vcgencmd measure_temp | grep -oE '[0-9.]+'); info "teplota CPU ${T} °C"
  awk "BEGIN{exit !($T<75)}" && pass "teplota OK" || warn "teplota ${T} °C – chlazení?"; fi
command -v node >/dev/null && info "node $(node -v)" || info "node není (nutný jen pro R.U.Ch.)"

echo "== Repo"
git fetch -q origin main 2>/dev/null && { L=$(git rev-parse --short HEAD); R=$(git rev-parse --short origin/main)
  [ "$L" = "$R" ] && pass "repo na origin/main ($L)" || warn "repo $L ≠ origin/main $R (auto-update to do 2 min srovná; nebo test na main neprošel – viz kmz-update)"; } || warn "git fetch selhal (síť?)"
if [ -n "$(git status --porcelain -- config/)" ]; then
  warn "config/ má živé změny pravidel (PUT /config) – auto-update je pozastavený, dokud je někdo necommitne do main:"
  git diff --stat -- config/ | sed 's/^/      /'
elif [ -z "$(git status --porcelain)" ]; then pass "pracovní strom čistý"
else warn "lokální změny mimo config/ (RPi je runner – update.sh je zahodí)"; fi

echo "== Backend"
if [ -x backend/.venv/bin/python ]; then pass "venv existuje"
  ( cd backend && .venv/bin/python -m pytest -q -x >/tmp/kmz-doctor-tests.log 2>&1 ) && pass "pytest: $(tail -1 /tmp/kmz-doctor-tests.log)" || fail "pytest selhal (/tmp/kmz-doctor-tests.log)"
else fail "backend/.venv chybí → bash deploy/rpi/setup.sh"; fi
if [ -f /etc/kmz.env ]; then pass "/etc/kmz.env existuje"
  grep -qE '^ANTHROPIC_API_KEY=.+' /etc/kmz.env && info "ANTHROPIC_API_KEY: nastaven" || info "ANTHROPIC_API_KEY: nenastaven (OK – pravidla běží bez LLM)"
  info "KMZ_LLM_PROVIDER=$(grep -oP '^KMZ_LLM_PROVIDER=\K\S+' /etc/kmz.env || echo anthropic)"
else warn "/etc/kmz.env chybí"; fi
[ -f /etc/sudoers.d/kmz ] && pass "sudoers pro restart API" || { has_systemd && warn "/etc/sudoers.d/kmz chybí – auto-update nerestartuje API"; }

echo "== Služby"
svc kmz-api.service 1; svc kmz-update.timer 1; svc kmz-tunnel.service 0; svc ruch-hub.service 0; svc ruch-tunnel.service 0

echo "== API ($API)"
H=$(curl -s --max-time 10 -w ' %{time_total}' "$API/health" 2>/dev/null)
if echo "$H" | grep -q '"ok":true'; then pass "health $(echo "$H" | grep -oE '"cases":[0-9]+') za $(echo "$H" | awk '{print $NF}') s"
  N=$(curl -s --max-time 30 "$API/stats" | grep -oE '"n_cases":[0-9]+' | cut -d: -f2); [ "${N:-0}" -ge 500 ] && pass "stats: $N případů" || fail "stats: ${N:-?} případů"
  G=$(curl -s --max-time 30 "$API/cases/SYN-0008" | python3 -c 'import sys,json;print(json.load(sys.stdin)["prediction"]["grade"])' 2>/dev/null)
  [ "$G" = V ] && pass "detail SYN-0008 = V" || fail "detail SYN-0008 = '${G:-?}' (čekáno V)"
  E=$(curl -s --max-time 30 "$API/cases/SYN-0008/fhir" | python3 -c 'import sys,json;print(len(json.load(sys.stdin)["entry"]))' 2>/dev/null)
  [ "${E:-0}" -gt 10 ] && pass "FHIR bundle ($E entries)" || fail "FHIR bundle"
  I=$(curl -s --max-time 30 "$API/interop/v1/mdtcore/SYN-0391?patient_id=P03" | grep -o '"contract": *"[^"]*"')
  [ -n "$I" ] && pass "interop MDTcore $I" || fail "interop MDTcore"
else fail "API neodpovídá na $API/health (systemctl status kmz-api; journalctl -u kmz-api -n 50; první start trvá 1–3 min)"; fi

echo "== Veřejné URL"
for pair in "kmz_tunnel_url.txt:/health:API" "ruch_hub_url.txt:/:R.U.Ch. hub"; do
  f="$HOME/${pair%%:*}"; rest="${pair#*:}"; path="${rest%%:*}"; name="${rest#*:}"
  if [ -s "$f" ]; then U=$(cat "$f"); C=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$U$path")
    [ "$C" = 200 ] && pass "$name zvenku: $U ($C)" || warn "$name: $U vrací $C"
  else info "$name: tunel nenastaven (~/${pair%%:*} chybí)"; fi
done
if has_systemd && systemctl list-unit-files kmz-update.service --no-legend 2>/dev/null | grep -q kmz-update; then
  echo "== Poslední auto-update"; journalctl -u kmz-update -n 3 --no-pager -o cat 2>/dev/null | sed 's/^/INFO  /'; fi

echo "== VÝSLEDEK: $P PASS, $W WARN, $F FAIL"
[ "$F" -eq 0 ]
