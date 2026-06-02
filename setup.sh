#!/usr/bin/env bash
# =============================================================================
# Maison Beaulieu v6 — Setup Assistant
# Interactive helper to reproduce the demo on a fresh machine / fresh org.
# Safe to re-run: every step is idempotent and asks before doing anything.
# See SETUP.md for the full walkthrough and the rationale behind each step.
# =============================================================================
set -uo pipefail

# --- make Homebrew tools reachable (Heroku/sf live here on the reference Mac) ---
export PATH="/opt/homebrew/bin:$PATH"

# --- pretty output --------------------------------------------------------------
BOLD=$'\033[1m'; DIM=$'\033[2m'; RED=$'\033[31m'; GRN=$'\033[32m'; YLW=$'\033[33m'; BLU=$'\033[34m'; RST=$'\033[0m'
ok()   { echo "${GRN}✔${RST} $*"; }
warn() { echo "${YLW}⚠${RST} $*"; }
err()  { echo "${RED}✘${RST} $*"; }
hdr()  { echo; echo "${BOLD}${BLU}━━ $* ━━${RST}"; }
ask()  { local p="$1" d="${2:-}" a; if [ -n "$d" ]; then read -r -p "$p [$d]: " a; echo "${a:-$d}"; else read -r -p "$p: " a; echo "$a"; fi; }
yes_no() { local p="$1" a; read -r -p "$p (y/N): " a; [[ "$a" =~ ^[Yy]$ ]]; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

ORG_ALIAS="LVMH"
PROXY_INSTALLER="https://raw.githubusercontent.com/xlengelle-sf/a2a-agentforce-installer/main/install.sh"

echo "${BOLD}Maison Beaulieu v6 — Setup Assistant${RST}"
echo "${DIM}Working directory: $ROOT${RST}"

# =============================================================================
# STEP 1 — Prerequisites
# =============================================================================
check_prereqs() {
  hdr "STEP 1 · Checking prerequisites"
  local missing=0

  check_one() { # name  cmd  install-hint
    if command -v "$2" >/dev/null 2>&1; then
      ok "$1 ($("$2" --version 2>/dev/null | head -1 || echo present))"
    else
      err "$1 missing — install: ${DIM}$3${RST}"; missing=1
    fi
  }

  check_one "Git"        git    "xcode-select --install  (or: brew install git)"
  check_one "Node.js"    node   "brew install node   (need ≥ 20)"
  check_one "npm"        npm    "ships with Node.js"
  check_one "Python 3"   python3 "brew install python"
  check_one "Salesforce CLI (sf)" sf "npm install -g @salesforce/cli"
  check_one "Heroku CLI" heroku "brew tap heroku/brew && brew install heroku"
  check_one "jq"         jq     "brew install jq"
  check_one "curl"       curl   "ships with macOS"

  # Node version gate (need >= 20)
  if command -v node >/dev/null 2>&1; then
    local major; major="$(node -p 'process.versions.node.split(".")[0]')"
    if [ "$major" -lt 20 ]; then warn "Node $major detected — the app pins 20.x; install Node 20+ (nvm install 20)"; fi
  fi

  if [ "$missing" -ne 0 ]; then
    err "Some prerequisites are missing. Install them (hints above) and re-run."
    if yes_no "Attempt to auto-install the missing ones with Homebrew now?"; then
      command -v brew >/dev/null 2>&1 || { err "Homebrew itself is missing: https://brew.sh"; return 1; }
      brew install git node python jq 2>/dev/null
      command -v sf     >/dev/null 2>&1 || npm install -g @salesforce/cli
      command -v heroku >/dev/null 2>&1 || { brew tap heroku/brew; brew install heroku; }
      ok "Auto-install attempted — re-run the script to re-check."
    fi
    return 1
  fi
  ok "All prerequisites present."
}

# =============================================================================
# STEP 2 — Logins (Heroku + a Salesforce session for CLI convenience)
# =============================================================================
check_logins() {
  hdr "STEP 2 · Logins"

  # Heroku
  if heroku auth:whoami >/dev/null 2>&1; then
    ok "Heroku logged in as $(heroku auth:whoami 2>/dev/null)"
  else
    warn "Not logged into Heroku."
    yes_no "Open 'heroku login' now?" && heroku login
  fi
}

# =============================================================================
# STEP 3 — Connect / link the target Salesforce org (alias LVMH)
# Two paths: (a) web login for an interactive session, or (b) just record the
# Connected-App Client Credentials in .env (what the *app* actually uses at runtime).
# =============================================================================
connect_org() {
  hdr "STEP 3 · Salesforce org (alias: $ORG_ALIAS)"

  if sf org display --target-org "$ORG_ALIAS" >/dev/null 2>&1; then
    ok "Org alias '$ORG_ALIAS' already authenticated."
    sf org display --target-org "$ORG_ALIAS" 2>/dev/null | grep -E "Username|Instance Url|Org Id" || true
  else
    warn "No '$ORG_ALIAS' alias yet."
    echo "  The CLI session is used for deploys (sf project deploy) and apex runs."
    echo "  The running app authenticates separately via Connected App Client Credentials (.env)."
    if yes_no "Authenticate the org via web login now (aliased as $ORG_ALIAS)?"; then
      local url; url="$(ask "Org instance URL" "https://login.salesforce.com")"
      sf org login web --alias "$ORG_ALIAS" --instance-url "$url" \
        && ok "Org linked as '$ORG_ALIAS'." \
        || err "Login failed (port 1717 conflicts are common — close other sf logins and retry)."
    fi
  fi
}

# =============================================================================
# STEP 4 — .env (runtime credentials for the Node app + the Python seed scripts)
# =============================================================================
ensure_env() {
  hdr "STEP 4 · Environment file (.env)"
  if [ -f .env ]; then
    ok ".env already exists — leaving it untouched."
    return 0
  fi
  if yes_no "No .env found. Create one interactively from .env.example?"; then
    cp .env.example .env
    echo "${DIM}Enter values (leave blank to fill in later by editing .env):${RST}"
    local inst ck cs ak pu pk
    inst="$(ask "SF_INSTANCE_URL" "https://login.salesforce.com")"
    ck="$(ask "SF_CONSUMER_KEY (Connected App)")"
    cs="$(ask "SF_CONSUMER_SECRET")"
    ak="$(ask "ANTHROPIC_API_KEY")"
    pu="$(ask "A2A_PROXY_URL (blank to set after proxy install)")"
    pk="$(ask "A2A_PROXY_KEY (blank disables experiences)")"
    # write safely with python (handles special chars in secrets)
    SF_INSTANCE_URL="$inst" SF_CONSUMER_KEY="$ck" SF_CONSUMER_SECRET="$cs" \
    ANTHROPIC_API_KEY="$ak" A2A_PROXY_URL="$pu" A2A_PROXY_KEY="$pk" \
    python3 - <<'PY'
import os
keys=["SF_INSTANCE_URL","SF_CONSUMER_KEY","SF_CONSUMER_SECRET","ANTHROPIC_API_KEY","A2A_PROXY_URL","A2A_PROXY_KEY"]
lines=[]
for k in keys:
    v=os.environ.get(k,"")
    lines.append(f"{k}={v}")
open(".env","w").write("\n".join(lines)+"\n")
print("  .env written.")
PY
    ok ".env created. It is git-ignored — keep it private."
  else
    warn "Skipped. Copy .env.example to .env and fill it before running the app."
  fi
}

# =============================================================================
# STEP 5 — Deploy Salesforce metadata (Apex + custom fields + Preferences__c)
#          then fix Field-Level Security (the classic silent-null trap).
# =============================================================================
deploy_salesforce() {
  hdr "STEP 5 · Deploy Salesforce metadata"
  sf org display --target-org "$ORG_ALIAS" >/dev/null 2>&1 || { warn "Org '$ORG_ALIAS' not linked (Step 3). Skipping."; return 0; }

  if yes_no "Deploy force-app (4 Apex classes, Product2 custom fields, Preferences__c) to $ORG_ALIAS?"; then
    sf project deploy start --source-dir force-app --target-org "$ORG_ALIAS" \
      && ok "Metadata deployed." || { err "Deploy failed — see output above."; return 1; }

    if yes_no "Grant Field-Level Security on the custom fields now (REQUIRED, else API reads null)?"; then
      sf apex run --file scripts/grant_fls.apex --target-org "$ORG_ALIAS" \
        && ok "FLS permission set created & assigned." || err "grant_fls.apex failed."
    fi
  fi
}

# =============================================================================
# STEP 6 — Seed / maintain products on the target org
#          Python scripts read SF_* from the environment (sourced from .env).
# =============================================================================
seed_products() {
  hdr "STEP 6 · Seed products & test data"
  [ -f .env ] || { warn "No .env (Step 4) — the Python scripts need SF_* vars. Skipping."; return 0; }

  # shellcheck disable=SC1091
  set -a; source .env; set +a
  if [ -z "${SF_CONSUMER_KEY:-}" ] || [ -z "${SF_CONSUMER_SECRET:-}" ]; then
    warn "SF_CONSUMER_KEY/SECRET empty in .env — fill them first. Skipping seed."
    return 0
  fi

  if yes_no "Create the 50 casual-chic products + base catalog on the org?"; then
    python3 scripts/create_50_products.py && ok "Products created." || err "create_50_products.py failed."
  fi
  if yes_no "Enrich products with style keywords / fit / sizes?"; then
    python3 scripts/enrich_products.py && ok "Products enriched." || err "enrich_products.py failed."
  fi
  if yes_no "Repair product images (fix duplicates/broken URLs)?"; then
    python3 scripts/fix_all_images.py && ok "Images fixed." || err "fix_all_images.py failed."
  fi
  if yes_no "Create the test Contact 'Caroline Martin' + her CRM preferences?"; then
    sf apex run --file scripts/create_contact.apex     --target-org "$ORG_ALIAS" && \
    sf apex run --file scripts/update_caroline_prefs.apex --target-org "$ORG_ALIAS" && \
      ok "Test contact + preferences seeded." || err "Contact/prefs apex failed."
  fi
}

# =============================================================================
# STEP 7 — A2A proxy (for the 'experiences' delegation)
#          Delegates to the OFFICIAL one-click installer; we don't reinvent it.
# =============================================================================
install_proxy() {
  hdr "STEP 7 · A2A Agentforce proxy (experiences)"
  echo "  The proxy is a separate Heroku app. The official installer handles deps,"
  echo "  Redis, secret generation and deploy, then you finish config in its web wizard."
  echo "  Repo: https://github.com/xlengelle-sf/a2a-agentforce-installer"
  echo
  echo "  ${DIM}Note: experiences are OPTIONAL. Without a proxy, products/comparison/care all still work.${RST}"
  if yes_no "Run the official A2A proxy installer now?"; then
    bash <(curl -fsSL "$PROXY_INSTALLER")
    echo
    warn "After it finishes: copy the proxy URL + delegate key into .env (A2A_PROXY_URL / A2A_PROXY_KEY),"
    warn "then register the 'tourism-curator' specialist agent in the proxy dashboard's Setup Wizard."
  else
    warn "Skipped. To do it later: bash <(curl -fsSL $PROXY_INSTALLER)"
  fi
}

# =============================================================================
# STEP 8 — Run locally and/or deploy the frontend app
# =============================================================================
run_app() {
  hdr "STEP 8 · Run / deploy the Maison Beaulieu app"
  if yes_no "Install npm dependencies now (npm install)?"; then
    npm install && ok "Dependencies installed." || err "npm install failed."
  fi
  if yes_no "Start the app locally (npm start → http://localhost:3000)?"; then
    echo "${DIM}Ctrl-C to stop and return.${RST}"
    npm start
  fi
  if yes_no "Deploy this app to a NEW Heroku app?"; then
    local name; name="$(ask "New Heroku app name (blank = auto)")"
    local region; region="$(ask "Region (us/eu)" "eu")"
    if [ -n "$name" ]; then heroku create "$name" --region "$region"; else heroku create --region "$region"; fi
    # push config vars from .env into Heroku (json-safe, never 'config -s')
    if [ -f .env ]; then
      ok "Pushing .env vars to Heroku…"
      while IFS='=' read -r k v; do
        [ -z "$k" ] && continue; case "$k" in \#*) continue;; esac
        [ -n "$v" ] && heroku config:set -a "${name:-$(heroku apps:info --json 2>/dev/null | jq -r .app.name)}" "$k=$v" >/dev/null
      done < .env
    fi
    # ensure a heroku git remote then push
    git remote get-url heroku >/dev/null 2>&1 || heroku git:remote ${name:+-a "$name"}
    git push heroku HEAD:main && ok "Deployed." || err "Push failed."
  fi
}

# =============================================================================
# Menu
# =============================================================================
menu() {
  while true; do
    hdr "Maison Beaulieu Setup — choose a step"
    cat <<MENU
  1) Check prerequisites
  2) Check logins (Heroku)
  3) Connect Salesforce org (alias $ORG_ALIAS)
  4) Create / check .env
  5) Deploy Salesforce metadata (+ FLS fix)
  6) Seed products & test data
  7) Install A2A proxy (experiences — optional)
  8) Run / deploy the app
  A) Run ALL in order (1→8)
  Q) Quit
MENU
    local c; c="$(ask "Selection" "A")"
    c="$(printf '%s' "$c" | tr '[:lower:]' '[:upper:]')"
    case "$c" in
      1) check_prereqs ;;
      2) check_logins ;;
      3) connect_org ;;
      4) ensure_env ;;
      5) deploy_salesforce ;;
      6) seed_products ;;
      7) install_proxy ;;
      8) run_app ;;
      A) check_prereqs && check_logins && connect_org && ensure_env && \
         deploy_salesforce && seed_products && install_proxy && run_app ;;
      Q) echo "Bye."; exit 0 ;;
      *) warn "Unknown selection: $c" ;;
    esac
  done
}

menu
