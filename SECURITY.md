# Security policy

dokan-toolkit is an offline library: it makes no network calls, stores no
data, and needs no credentials. The main risks are therefore incorrect
money maths or a malformed payment/WhatsApp link.

If you find a bug that could produce a wrong amount, a wrong payee, or a
link to the wrong number, please open a GitHub issue with a minimal
reproduction using fictional data. Do not include real customer phone
numbers, UPI ids, or other personal data in issues.
