#!/usr/bin/env bash
# Deploy Pehredaar's call screener to AWS and test it, in one go.
#
#   git clone https://github.com/mayankwadaskar-byte/pehredaar-winter-hacks && cd pehredaar-winter-hacks
#   bash scripts/deploy.sh
#
# Run it in AWS CloudShell (us-east-1). It:
#   1. checks that Bedrock answers,
#   2. asks for the Telegram bot token (hidden) and saves it in SSM Parameter Store,
#   3. finds the family group's chat ID,
#   4. deploys the SAM stack,
#   5. sends a scam line and a genuine line to the judge and shows what it decided.
# Running it again is safe: it reuses the saved token and updates the stack.
#
# Optional settings:  SKIP_BEDROCK_CHECK=1 (deploy even if Bedrock isn't answering yet)
#                     MODEL_ID=...  TELEGRAM_CHAT_ID=...  PARENT_NAME=...  bash scripts/deploy.sh

set -euo pipefail

REGION=us-east-1
export AWS_REGION=$REGION AWS_DEFAULT_REGION=$REGION
STACK=pehredaar
MODEL_ID="${MODEL_ID:-us.amazon.nova-lite-v1:0}"
PARENT_NAME="${PARENT_NAME:-Maa}"
PARAM=/pehredaar/telegram-bot-token

step() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
ok()   { printf '   \033[32m✓\033[0m %s\n' "$1"; }
fail() { printf '   \033[31m✗ %s\033[0m\n' "$1" >&2; exit 1; }

cd "$(dirname "$0")/.."

step "1/5 AWS account"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text) || fail "AWS isn't signed in. On your own computer, run: aws login --region us-east-1   (or use AWS CloudShell)."
ok "account $ACCOUNT, region $REGION"
command -v sam >/dev/null || fail "SAM CLI not found. On a Mac: brew install aws-sam-cli   (AWS CloudShell already has it)."

step "2/5 Bedrock model ($MODEL_ID)"
if ANSWER=$(aws bedrock-runtime converse --region "$REGION" --model-id "$MODEL_ID" \
      --messages '[{"role":"user","content":[{"text":"Reply with one word: ready"}]}]' \
      --query 'output.message.content[0].text' --output text 2>&1); then
  ok "the model answered: $ANSWER"
elif [ -n "${SKIP_BEDROCK_CHECK:-}" ]; then
  echo "$ANSWER" | head -3 >&2
  echo "   ! Bedrock didn't answer; going on anyway (SKIP_BEDROCK_CHECK). Until it does, the keyword rules decide."
else
  echo "$ANSWER" >&2
  if echo "$ANSWER" | grep -qi "verif"; then
    fail "AWS is still verifying your account. Wait, then run this again; or run SKIP_BEDROCK_CHECK=1 bash scripts/deploy.sh to deploy the rest now."
  fi
  fail "Bedrock didn't answer. Open Amazon Bedrock > Model access in us-east-1, enable the model, wait a minute and run this again."
fi

step "3/5 Telegram"
if aws ssm get-parameter --region "$REGION" --name "$PARAM" >/dev/null 2>&1 && [ -z "${NEW_TOKEN:-}" ]; then
  ok "bot token already saved in SSM (run with NEW_TOKEN=1 to replace it)"
  TOKEN=$(aws ssm get-parameter --region "$REGION" --name "$PARAM" --with-decryption --query Parameter.Value --output text)
else
  echo "   Paste the bot token from @BotFather and press Enter (it won't show on screen):"
  read -rs TOKEN
  [ -n "$TOKEN" ] || fail "No token given."
fi

BOT=$(curl -s "https://api.telegram.org/bot$TOKEN/getMe" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["result"]["username"] if d.get("ok") else "")')
[ -n "$BOT" ] || fail "Telegram didn't accept that token. Check it with @BotFather and run this again with NEW_TOKEN=1."
ok "bot @$BOT works"

aws ssm put-parameter --region "$REGION" --name "$PARAM" --type SecureString --value "$TOKEN" --overwrite >/dev/null
ok "token saved in SSM as $PARAM"

find_chat() {
  curl -s "https://api.telegram.org/bot$TOKEN/getUpdates" | python3 -c '
import sys, json
seen = {}
for u in json.load(sys.stdin).get("result", []):
    for key in ("message", "my_chat_member", "channel_post"):
        chat = (u.get(key) or {}).get("chat")
        if chat and chat.get("type") in ("group", "supergroup"):
            seen[chat["id"]] = chat.get("title", "")
for cid, title in seen.items():
    print(f"{cid}\t{title}")'
}

CHAT_ID="${TELEGRAM_CHAT_ID:-}"
while [ -z "$CHAT_ID" ]; do
  CHATS=$(find_chat)
  if [ -z "$CHATS" ]; then
    echo "   No group found yet. In Telegram: make a family group, add @$BOT to it, and send /start@$BOT in the group."
    read -rp "   Press Enter when done... " _
    continue
  fi
  if [ "$(echo "$CHATS" | wc -l)" -eq 1 ]; then
    CHAT_ID=$(echo "$CHATS" | cut -f1)
  else
    echo "$CHATS" | nl -w4 -s') '
    read -rp "   Which group gets the alerts? Number: " N
    CHAT_ID=$(echo "$CHATS" | sed -n "${N}p" | cut -f1)
  fi
done
ok "alerts go to chat $CHAT_ID"
unset TOKEN

step "4/5 Deploy the stack (takes 2-4 minutes)"
STATUS=$(aws cloudformation describe-stacks --stack-name "$STACK" --query "Stacks[0].StackStatus" --output text 2>/dev/null || true)
if [ "$STATUS" = "ROLLBACK_COMPLETE" ]; then
  echo "   An earlier attempt failed and left an empty stack behind; removing it first."
  aws cloudformation delete-stack --stack-name "$STACK"
  aws cloudformation wait stack-delete-complete --stack-name "$STACK"
fi
sam deploy --stack-name "$STACK" --region "$REGION" --capabilities CAPABILITY_IAM \
  --resolve-s3 --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "TelegramChatId=$CHAT_ID" "BedrockModelId=$MODEL_ID" "ParentName=$PARENT_NAME"
FN=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='ScreenFunctionArn'].OutputValue" --output text)
ok "deployed; screen function: $FN"

step "5/5 Test the judge"
try_line() {
  local label="$1" text="$2"
  local payload
  payload=$(python3 -c 'import json,sys; print(json.dumps({"inputTranscript": sys.argv[1], "sessionId": "deploy-test", "sessionState": {"sessionAttributes": {"caller": "+15550100"}, "intent": {"name": "ScreenCall"}}}))' "$text")
  aws lambda invoke --region "$REGION" --function-name "$FN" --cli-binary-format raw-in-base64-out \
    --log-type Tail --payload "$payload" /tmp/pehredaar-out.json --query LogResult --output text \
    | base64 -d > /tmp/pehredaar-log.txt
  python3 - "$label" <<'EOF'
import json, re, sys
out = json.load(open("/tmp/pehredaar-out.json"))
attrs = out.get("sessionState", {}).get("sessionAttributes", {})
log = open("/tmp/pehredaar-log.txt").read()
m = re.search(r'"source": "([^"]+)"', log)
print(f"   {sys.argv[1]}: verdict={attrs.get('verdict')} scam_type={attrs.get('scam_type')} "
      f"confidence={attrs.get('confidence')} decided_by={m.group(1) if m else '?'}")
if "Traceback" in log or "ERROR" in log:
    print("   (the function logged an error; last lines below)")
    print("\n".join("     " + l for l in log.strip().splitlines()[-8:]))
EOF
}
try_line "Scam call   " "Main bijli vibhag se bol raha hoon. Aaj raat bijli kat jayegi, abhi payment kar dijiye."
try_line "Genuine call" "Namaste, main Sharma clinic se bol raha hoon. Kal subah das baje aapka checkup hai, yaad dilane ke liye phone kiya."

cat <<EOF

Done. What to check:
  - The scam line should say verdict=SCAM and the genuine one GENUINE, with decided_by=ai (or ai+rules).
    decided_by=rules means Bedrock didn't answer in time and the keyword rules decided.
  - Your Telegram group should have one alert, for the scam line.
  - Add family numbers:   python3 scripts/add_contact.py "+91 98765 43210" Rahul
  - Next: the Lex bot and Amazon Connect, in docs/setup.md.
EOF
