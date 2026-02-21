import re

# Read the file
with open('bank-a/templates/bank_dashboard.html', 'r') as f:
    content = f.read()

# Replace fetch calls to include credentials
content = content.replace(
    "fetch('/api/incoming-trades')",
    "fetch('/api/incoming-trades', { credentials: 'include' })"
)
content = content.replace(
    "fetch('/api/confirmed-trades')",
    "fetch('/api/confirmed-trades', { credentials: 'include' })"
)
content = content.replace(
    "fetch('/api/initiate-trade', {",
    "fetch('/api/initiate-trade', { credentials: 'include',"
)
content = content.replace(
    "fetch('/api/accept-trade', {",
    "fetch('/api/accept-trade', { credentials: 'include',"
)
content = content.replace(
    "fetch('/api/reject-trade', {",
    "fetch('/api/reject-trade', { credentials: 'include',"
)

# Write back
with open('bank-a/templates/bank_dashboard.html', 'w') as f:
    f.write(content)

print("Done - Added credentials: include to all fetch calls")
