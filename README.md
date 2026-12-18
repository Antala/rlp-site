# rlp-site

The website of the Refugee Language Project, at refugeelanguageproject.org: an overview of the project, how a community starts its own language, and how the software fits together for developers.

The site is plain HTML and CSS in `public/`, with no framework, no build step, no JavaScript, and nothing loaded from another site: no analytics, cookies, web fonts or third-party scripts.

| Path | Page |
|---|---|
| `public/index.html` | Overview |
| `public/communities/index.html` | Communities |
| `public/developers/index.html` | Developers |
| `public/further-information/index.html` | Further information: licences, research basis, contact |
| `public/404.html` | Page not found |

Every page shares `public/style.css` and repeats the same header and footer, so a change to either is made on every page.

## Preview

```sh
python3 -m http.server -d public
```

Then open http://localhost:8000. Python's server shows its own error page for a missing address, not `404.html`.

## Test

```sh
make test
```

It checks that every page is well-formed HTML, with every element closed explicitly; that each has a doctype, a `lang` attribute and a title; that no id is used twice; and that every internal link and asset resolves, including the id a link names after `#`. Links to other sites are not checked. Requires Python 3.10 or later.

## How it is served

Cloudflare serves `public/` at refugeelanguageproject.org as Workers static assets, with no Worker script, as `wrangler.jsonc` sets out. Deploy with `npx wrangler deploy`. An address such as `/developers/` serves `public/developers/index.html`, and an address with no file serves `public/404.html` with status 404.

`public/_headers` gives every response a Content-Security-Policy that allows only this site's own stylesheet and images, no referrer, `nosniff`, and Strict-Transport-Security, so browsers use HTTPS only. Python's preview server ignores it.

## Licence

[CC BY 4.0](LICENSE). You may copy and change the site for any purpose, as long as you credit the Refugee Language Project.
