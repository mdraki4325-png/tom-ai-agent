#!/usr/bin/env bash
set -euo pipefail

# টম (Tom) এজেন্টকে প্রতিদিন সকাল ৯:৩০ টায় (বাংলাদেশ সময়) অটো চালানোর cron স্ক্রিপ্ট
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="$(command -v python3)"
LOG_FILE="${PROJECT_DIR}/data/tom_cron.log"

mkdir -p "${PROJECT_DIR}/data"

# UTC সময় অনুযায়ী ০৩:৩০ = বাংলাদেশ সময় সকাল ০৯:৩০
# আপনার সিস্টেমের টাইমজোন যদি Asia/Dhaka হয় তবে CRON_SCHEDULE="30 9 * * *" দিন
SYS_TZ="$(timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone 2>/dev/null || echo UTC)"
if [[ "${SYS_TZ}" == "Asia/Dhaka" ]]; then
  CRON_SCHEDULE="30 9 * * *"
else
  CRON_SCHEDULE="30 3 * * *"
fi

CRON_LINE="${CRON_SCHEDULE} cd ${PROJECT_DIR} && ${PYTHON_BIN} -m tom.main >> ${LOG_FILE} 2>&1 # TOM_AI_AGENT"

EXISTING="$(crontab -l 2>/dev/null | grep -v '# TOM_AI_AGENT' || true)"
printf "%s\n%s\n" "${EXISTING}" "${CRON_LINE}" | sed '/^$/d' | crontab -

echo "✓ টমের ডেইলি শিডিউল সেট হয়ে গেছে!"
echo "  সিস্টেম টাইমজোন: ${SYS_TZ}"
echo "  সময়সূচি: ${CRON_SCHEDULE} (বাংলাদেশ সময় সকাল ৯:৩০ মিনিট)"
echo "  লগ ফাইল: ${LOG_FILE}"
echo "  বর্তমান cron তালিকা দেখতে লিখুন: crontab -l"
