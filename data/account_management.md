# Account Management & Security Guide

## 1. Changing Your Email Address

To update the email address associated with your account:

1. Log in to your account at app.example.com
2. Go to **Profile → Account Settings → Email Address**
3. Enter your new email address and click **Send Verification**
4. Check your new inbox for a verification link (expires in 30 minutes)
5. Click the link to confirm the change

**Note:** If you no longer have access to the original email address, contact support@example.com with a government-issued photo ID for identity verification.

---

## 2. Two-Factor Authentication (2FA)

We strongly recommend enabling 2FA to protect your account.

**Supported 2FA methods:**
- Authenticator app (Google Authenticator, Authy, 1Password)
- SMS (not recommended for high-security accounts)
- Hardware security key (FIDO2/WebAuthn — Enterprise plan only)

**To enable 2FA:**
1. Navigate to **Settings → Security → Two-Factor Authentication**
2. Select your preferred method
3. Follow the on-screen setup steps
4. Save your backup codes in a secure location

**Lost your 2FA device?**
- Use one of your saved backup codes to log in
- If backup codes are also lost, contact security@example.com — identity verification required

---

## 3. User Roles and Permissions

| Role           | Permissions |
|----------------|-------------|
| Owner          | Full access: billing, team management, API keys, all data |
| Admin          | All permissions except billing and ownership transfer |
| Developer      | API keys, project settings, read/write data access |
| Viewer         | Read-only access to dashboards and reports |

To change a team member's role: **Team → Members → [name] → Edit Role**

---

## 4. Audit Logs

Enterprise and Pro accounts have access to audit logs showing:
- Login events (IP address, device, timestamp)
- API key creation and rotation
- Permission changes
- Data export events
- Billing changes

Access logs at: **Dashboard → Security → Audit Log**
Logs are retained for 12 months (Enterprise) or 3 months (Pro).

---

## 5. Account Deletion

To permanently delete your account:
1. Go to **Settings → Account → Delete Account**
2. Type `DELETE` to confirm
3. A final confirmation email will be sent — click the link within 24 hours

**Important:** Account deletion is irreversible. All data, API keys, and billing records will be permanently removed after a 30-day grace period. Download any data you need before proceeding.

---

## 6. Single Sign-On (SSO)

Enterprise customers can configure SSO using:
- SAML 2.0
- OpenID Connect (OIDC)

Contact your account manager or email enterprise@support.example.com to set up SSO for your organisation.

---

## 7. Session Management

- Sessions expire after 30 days of inactivity by default
- Admins can set shorter session timeouts under **Team Settings → Security**
- To log out all active sessions: **Settings → Security → Active Sessions → Log Out All**
