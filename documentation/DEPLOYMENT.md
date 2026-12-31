# Put WareMind online

`Dockerfile` builds the website and serves it with the API from one address. `render.yaml` describes that for Render.

## Steps (Render)

1. Push the project to GitHub.
2. Sign in at render.com with your GitHub account.
3. New > Blueprint > choose the `WareMind` repository > Apply.
4. Wait for the build to finish, then open the address shown on the `waremind` service.
5. Choose "Create account" to make your own company, then add sample warehouses and products.

Every later `git push` to the main branch updates the site.

## Free plan limits (checked 27 Dec 2026, https://render.com/docs/free)

- The site sleeps after 15 minutes without visitors; the next visit takes about a minute. Open it shortly before an interview.
- **The free database expires 30 days after it is created.** Deploy close to when you need it, or move to a paid database.

## Settings

| Name | Needed | Meaning |
|---|---|---|
| `DATABASE_URL` | yes | PostgreSQL address. `postgresql://` is accepted. |
| `SECRET_KEY` | yes | At least 32 random characters. Signs the login tokens. |
| `ALLOW_REGISTRATION` | no | `false` stops new companies signing up. Default `true`. |
| `PORT` | no | Set by the host. Default 8000. |

## Status

The single-server build has been tested locally. The Docker image and the Render setup have not been run on a real host yet.
