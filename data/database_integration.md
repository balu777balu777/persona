# Database & Integration Troubleshooting

## 1. Supported Database Integrations

Our platform supports the following database connectors:

| Database       | Connector Version | Authentication        |
|----------------|-------------------|-----------------------|
| PostgreSQL     | 14, 15, 16        | Username/password, SSL certificates |
| MySQL          | 8.0+              | Username/password, TLS |
| MongoDB        | 6.0+              | Connection string, TLS |
| Redis          | 7.x               | AUTH password, TLS    |
| Snowflake      | Current           | OAuth 2.0, key-pair   |
| BigQuery       | Current           | Service account JSON  |

---

## 2. Common Database Connection Errors

### Error: "Connection refused" or Timeout

**Causes:**
- Firewall blocking outbound port (PostgreSQL default: 5432, MySQL: 3306)
- Database server not running
- Incorrect host or port in connection string

**Resolution:**
1. Confirm the database server is running: `systemctl status postgresql`
2. Whitelist our platform's IP range in your firewall: `34.120.0.0/16`
3. Test connectivity from your server: `telnet your-db-host 5432`
4. Verify connection string format: `postgresql://user:password@host:5432/dbname`

---

### Error: "SSL required" or Certificate Mismatch

**Resolution:**
1. Enable SSL on your database server (PostgreSQL example):
   ```
   ssl = on
   ssl_cert_file = 'server.crt'
   ssl_key_file = 'server.key'
   ```
2. Upload your CA certificate under **Integrations → Database → SSL Certificate**
3. Set `sslmode=require` or `sslmode=verify-full` in your connection string

---

### Error: "Too many connections"

PostgreSQL default max connections is 100. Under heavy load this can be exhausted.

**Resolution:**
- Deploy PgBouncer as a connection pooler in front of PostgreSQL
- Increase `max_connections` in `postgresql.conf` (requires restart)
- Audit and close idle connections: `SELECT * FROM pg_stat_activity WHERE state = 'idle';`

---

## 3. Internal Server Errors (HTTP 500) from Database Integration

If our platform returns a 500 error when using a database integration:

1. **Check integration logs:** Dashboard → Integrations → [Integration Name] → View Logs
2. **Common log error patterns:**
   - `ERROR: relation "tablename" does not exist` → table name mismatch; check case sensitivity
   - `ERROR: permission denied for table` → grant SELECT/INSERT/UPDATE on required tables
   - `FATAL: password authentication failed` → rotate credentials and update in Dashboard → Integrations
3. **Test connection:** Dashboard → Integrations → [Integration Name] → Test Connection
4. If the test fails, re-enter credentials and save

---

## 4. Webhook Integration Issues

### Webhooks not being received

1. Verify the endpoint URL is publicly accessible (not localhost or behind a VPN)
2. Ensure the endpoint returns HTTP `200 OK` within 10 seconds — otherwise it's marked failed
3. Check webhook delivery logs: Dashboard → Webhooks → Delivery History
4. Retry failed deliveries manually from the delivery history screen

### Signature verification failing

Always verify the `X-Signature-256` header on incoming webhooks (see API Troubleshooting Guide for code sample).

---

## 5. Third-Party OAuth Integrations (Google, Slack, GitHub)

If an OAuth integration stops working:
1. Revoke and re-authorise the connection: Dashboard → Integrations → [Service] → Reconnect
2. Ensure the OAuth app has not exceeded scope permissions
3. Check if the third-party service has revoked access (common after password changes)

---

## 6. Data Sync Errors

If data sync between our platform and an external tool falls behind:
- Check the sync queue status: Dashboard → Integrations → Sync Status
- A sync lag greater than 15 minutes triggers an automatic alert email
- Force a manual sync: Dashboard → Integrations → [Integration] → Sync Now
- If manual sync fails, check available disk space and database write permissions
