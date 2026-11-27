# WebUI token input readiness repair

## Trigger and baseline
The user could not obtain the QR from the Codex client and requested WebUI login. Container restart succeeded; authenticated WebUI account-list and QR APIs returned success, while unauthenticated access returned Unauthorized. The user subsequently reported that the WebUI only showed the instruction to obtain the login key from startup logs and did not proceed.

## Evidence and change
The deployed login component initializes its checking flag to true and disables the Token input while the flag is true. Its startup effect attempts browser passkey authentication and only clears the flag in the attempt's finally callback. Browser credential requests can remain pending, so the ordinary Token route is blocked unnecessarily.

A minimal container-only frontend patch clears the checking flag before starting that same passkey attempt. Passkey verification, ordinary Token hashing/checks, two-factor handling and login destinations remain unchanged. This is a usability correction, not removal of authentication. The original asset is backed up privately at `/tmp/napcat-webui-input-gieaide8/web_login.before.js`; a future container replacement can restore the upstream asset and lose this local patch.

## Credential handling and rejected alternative
Automatic approval review rejected creating a temporary credential-bearing static login page: it would expose an effective bearer credential through a static endpoint, and the user had not specifically authorized that mechanism. No such page was created. The safer alternative is ordinary manual Token login. The existing management key was copied to a mode-0600, Git-ignored local file for the user to read. The key itself, QR data, login URLs containing keys, credentials and account identifiers are excluded from this record and ordinary logs.

## Validation and limitations
Verified the narrow pre-change snippet appears exactly once, checked changed JavaScript syntax using the host Node runtime, and verified the HTTP-served login asset contains the corrected snippet. The first syntax-check attempt used the container's nonexistent node binary and made no change; the successful check used the installed host Node executable. The credential file's mode and Git-ignore rule were verified. No QQ messages, model calls or browser credential bypass were performed.

Actual user-browser interaction remains to be verified. The browser must force-refresh to load the updated asset; its previous cached script may still show the old state. Mobile QQ confirmation is still necessary after WebUI authentication. Do not report QQ online until reverse transport and online heartbeat confirm recovery.

## User-reported failure and rollback

The user subsequently reported a blank page and requested a local QR image instead. The patched login asset was restored byte-for-byte from its private backup. HTTP/syntax checks did not establish usable browser behavior; no claim is made that the patch fixed the actual browser. A freshly requested QR was saved locally as a private PNG. A bounded ten-minute local worker follows client QR changes and stops on authenticated QQ login, without messages, public static credential pages or further frontend changes. Mobile confirmation and reverse-transport health remain required.
