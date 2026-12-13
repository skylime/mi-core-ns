CRON="30 9 * * * /opt/core/bin/glue-check.py"

if ! mdata-get disable_glue_check >/dev/null 2>&1; then
	(crontab -l 2>/dev/null || true; echo "$CRON" ) | sort | uniq | crontab
fi