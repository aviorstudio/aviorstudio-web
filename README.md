<!-- Generated from private documentation source. Do not edit directly. Source SHA256: 977d39f4d6690aa92aafa4ce4b687a7999c9f4608ecd7b5032edf66948fd579f -->

# aviorstudio-web

Static website built with Astro.

Install [mise](https://mise.jdx.dev/), then run the contributor tasks from the checkout root.

```sh
mise run setup   # Install the locked tools and verify the Akros binary
mise run dev     # Start the local Astro server
mise run check   # Run the complete contributor gate
mise run build   # Generate dist/
```

Ctrl-C stops development. The website needs no runtime credentials or credential `.env` file. Build and export checks record the exact input and output hashes in `.artifacts/verification`.

`mise run dev` owns the checkout’s foreground process tree. Dependency preparation and the application use an isolated local environment through the pinned optional ghenv CLI; no account is needed. Startup refuses changes to the native task policy during preparation. `mise run stop` stops only that checkout, and `mise run clean` refuses cleanup while its session is active.

## Contributor task interface

Contributor tool versions and task entry points live in the native Mise configuration. Use `mise run lint` for source checks, `mise run test` for the applicable behavioral tests, and `mise run check` for the complete supported gate. `mise run clean` removes declared generated outputs while preserving source, credentials and retained data. Use `mise run dev` and `mise run stop` for this checkout's owned local session.

Built exports enforce the product byte limits in `scripts/site-budget.toml`: 2.5 MiB total, 512 KiB per file, 64 KiB gzip HTML per page and 128 KiB gzip JavaScript in aggregate. `mise run artifact-check` checks these actual output bytes alongside metadata and accessible markup. Browser acceptance covers responsive layout, images and keyboard use.
