# Odoo + GreenMail Docker Environment

A safe email testing sandbox for Odoo developers. **No emails are ever sent to the real world** - GreenMail intercepts everything locally.

## Why Use This?

- Test outgoing emails (quotations, invoices, notifications) without spamming real addresses
- Simulate customer replies and verify they link to the correct Odoo records
- Full email round-trip testing in an isolated environment
- Pre-configured addon installs mail servers automatically

## Repository Structure

```
├── docker-compose.yml          # Odoo 19 + PostgreSQL 17 + GreenMail
├── config/
│   └── odoo.conf               # Odoo configuration (SMTP pre-configured)
├── addons/
│   └── greenmail_demo/         # Demo addon with partners & mail servers
├── mail_client_example/        # FastAPI app to view/send GreenMail emails
└── docs/                       # Screenshots for documentation
```

## Quick Start

### Prerequisites

- Docker and Docker Compose

### Start the Environment

```bash
docker compose up -d
```

### Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| Odoo | http://localhost:8069 | Main application |
| GreenMail API | http://localhost:8080 | REST API for emails |
| Mail Client | http://localhost:3000 | Web UI for GreenMail (requires setup) |

## Mail Client Setup

> **Note:** GreenMail does not include a built-in web interface - it only exposes a REST API at port 8080. The mail client included in this repository is a custom FastAPI application created specifically for this project to provide a convenient web UI for viewing and sending test emails.

**Set up the mail client before proceeding to Odoo configuration:**

```bash
cd mail_client_example
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --port 3000 --reload
```

Alternatively, run `./run.sh` as a shortcut to `uvicorn server:app --port 3000 --reload`

Open http://localhost:3000

### Features

- View all mailboxes (auto-discovered from GreenMail)
- Read emails with attachments
- Send new emails
- Reply to existing emails

## Setup Walkthrough

### Step 1: Install the GreenMail Demo Addon

Navigate to **Apps** in Odoo and install **GreenMail Demo Setup**.

![Install GreenMail Demo](docs/1-install_greenmail_demo_app.png)

### Step 2: Demo Contacts Created

The addon automatically creates demo contacts for testing.

![Demo Contacts](docs/2-demo_contacts_created.png)

### Step 3: Configure Incoming Mail Server

Go to **Settings → Technical → Incoming Mail Servers**. The GreenMail IMAP server is pre-configured.

![Incoming Mail Server](docs/3-incoming_mail_server.png)

### Step 4: Test and Confirm Incoming Server

Click **Test & Confirm** to verify the connection.

![Test Incoming Server](docs/4-incoming_mail_server_test_and_confirm.png)

### Step 5: Configure Outgoing Mail Server

Go to **Settings → Technical → Outgoing Mail Servers**. The GreenMail SMTP server is pre-configured.

![Outgoing Mail Server](docs/5-outgoing_mail_server.png)

### Step 6: Test Connection (Initial Error)

The connection test will fail if the admin user has no email set.

![Test Connection Error](docs/6-outgoing_mail_server_test_connection.png)

### Step 7: Set Admin User Email

Go to **Settings → Users** and set the admin email to `test@example.com`.

![Set Admin Email](docs/7-set_admin_user_email.png)

### Step 8: Test Connection Success

Return to the outgoing mail server and test again. It should now succeed.

![Test Connection Success](docs/8-outgoing_mail_server_test_connection_success.png)

### Step 9: GreenMail Client Ready

The mail client is ready to display intercepted emails.

![GreenMail Client](docs/9-greenmail_client.png)

## Testing Email Flow

### Step 1: Send an Email from Odoo

Create a quotation and send it by email.

![Send Order by Email](docs/10-send_order_by_email.png)

### Step 2: Email Received in GreenMail

The email appears in the GreenMail client (no real email sent).

![Email in GreenMail](docs/11-email_received_green_mail.png)

### Step 3: Reply as Customer

Use the mail client to simulate a customer reply.

![Customer Reply](docs/12-answer_from_customer.png)

### Step 4: Run Fetchmail Cronjob

Go to **Settings → Technical → Scheduled Actions** and run the **Fetchmail Service** action.

![Fetchmail Cronjob](docs/13-incoming_mails_cronjob.png)

### Step 5: Reply Appears in Sale Order Chatter

The customer's reply is automatically linked to the original Sale Order.

![Reply in Chatter](docs/14-customer_answer_in_sale_order_chatter.png)

## Why GreenMail is Safe

| Feature | Benefit |
|---------|---------|
| All emails trapped locally | No external delivery, no accidental spam |
| Auto-creates accounts | First email to any address creates that mailbox |
| Authentication disabled | No setup needed for test credentials |
| In-memory storage | All data cleared on container restart |

## GreenMail Ports Reference

| Port | Protocol | Purpose |
|------|----------|---------|
| 3025 | SMTP | Send emails |
| 3110 | POP3 | Fetch emails (alternative) |
| 3143 | IMAP | Fetch emails |
| 3465 | SMTPS | Send emails (SSL) |
| 3993 | IMAPS | Fetch emails (SSL) |
| 3995 | POP3S | Fetch emails (SSL, alternative) |
| 8080 | HTTP | REST API |

## Default Credentials

| Service | User | Password |
|---------|------|----------|
| Odoo Admin | admin | (set on first launch) |
| PostgreSQL | odoo | odoo |
| GreenMail | any | any (auth disabled) |

## Demo Data

The `greenmail_demo` addon creates:

- **Demo Customer Alice** - alice@demo.test
- **Demo Customer Bob** - bob@demo.test
- **Demo Supplier Charlie** - charlie@supplier.test
- Pre-configured incoming mail server (IMAP on mailserver:3143)
- Pre-configured outgoing mail server (SMTP on mailserver:3025)

## Summary

This environment provides a complete email testing sandbox for Odoo development. You can safely test outgoing emails, simulate customer replies, and verify that messages link correctly to Odoo records - all without any risk of sending emails to real addresses. GreenMail traps everything locally, making it ideal for development and QA workflows.

> **Warning:** This setup is intended for development and testing only. Do not use GreenMail in production - emails are stored in memory and lost on restart, authentication is disabled, and there is no delivery to real mail servers.
