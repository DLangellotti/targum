# daf-renderer, vendored

[TalmudLab/daf-renderer](https://github.com/TalmudLab/daf-renderer) 1.1.4, commit
`b2818adfd245e4a4857ad941d1d76e6e2eb42c62` (2021-06-14), MIT, © 2020 Dan Jutan and Shaun
Regenbaum (`LICENSE`). It lays out the daf in the reader (`../../daf.js`,
targum-internal#775).

**One change from the release.** `dist/daf-renderer.min.js` created a `<style>` element and
wrote its stylesheet into it. A reader's styles are pinned by hash, with no
`'unsafe-inline'`, so that element would be refused. The stylesheet is now
`daf-renderer.css`, carried with the page like any other, and the call that injected it is
replaced by `void 0`. Nothing else in the script is touched. It makes no network request.
