# Screen tests

A real browser registers a new company and uses every screen. Each run makes its own company, so use a development
database, never the live one.

```
python3 -m venv e2e/.venv
e2e/.venv/bin/pip install -r e2e/requirements.txt
e2e/.venv/bin/playwright install --with-deps chromium
e2e/.venv/bin/python e2e/screens.py        # app running as in README (website on port 5173)
```

`e2e/phone.py` (run the same way) checks every screen at phone widths.

`APP_URL` tests another address. `SCREENSHOTS=some-folder` saves pictures.
