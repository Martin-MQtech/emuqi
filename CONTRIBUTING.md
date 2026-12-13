# Contributing to emuqi

Thanks for your interest in **emuqi** — the AI-native B2B global trade platform & automation suite behind [emuqi.com](https://www.emuqi.com). Contributions of all sizes are welcome.

## Ways to contribute

- **Report a problem:** broken links, layout issues, wrong or outdated product data, or translation slips. Please [open an issue](https://github.com/Martin-MQtech/emuqi/issues) with the page URL and a short description.
- **Suggest a micro-tool:** ideas for B2B workflow helpers (calculators, spec-sheet generators, outreach templates) are especially welcome — describe the real-world scenario it would solve.- **Improve content:** corrections to technical facts, certificates, or translations (EN/ZH) help keep the site trustworthy for buyers.
- **Improve content:** corrections to technical facts, certificates, or translations (EN/ZH) help keep the site trustworthy for buyers.
- **Fix code:** performance, accessibility, SEO/GEO metadata, and build/CI improvements.

## Making a change

1. Fork the repository and create a branch from `main`.
2. Keep changes focused — one topic per pull request.
3. Run the site locally before submitting:

   ```bash
   python3 -m http.server 8000
   ```
   Then open the local address printed by the server (port 8000) in your browser.
4. Describe the user-visible effect of your change in the pull request. Screenshots help for visual changes.

## Project conventions

- The site is intentionally zero-dependency: plain HTML5/CSS3/vanilla JS, no build step.
- Match the existing design system (see `DESIGN.md`) and keep pages fast on slow networks.
- Product data must stay accurate — cite a source when changing specifications or certificate details.
- Commit messages follow a `type(scope): summary` style, e.g. `fix(seo): correct canonical URL on hub page`.

## Maintenance

`main` is deployed automatically (GitHub Pages mirror via GitHub Actions; primary domain via Hostinger Git integration). Tagged releases mark production milestones — see [Releases](https://github.com/Martin-MQtech/emuqi/releases).

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).

   Then open <http://localhost:8
