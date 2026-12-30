# Choosing the stack

A stack or a package is taken because it passes these checks, not because it is the first one remembered. Light: it
pulls in little and ships few bytes. Trusted: someone maintains it, the version has no open advisory, and its license
allows the use.

## In order

1. **Is a package needed at all?** The platform, the standard library or the framework may already do the job.
2. **Shortlist two or three** from the [sources](#sources). What the team already runs is one of them.
3. **Check each one.**

   | Check | Passes when | Look at |
   |---|---|---|
   | Maintained | released in the last year, or plainly finished; not deprecated | deps.dev, the registry |
   | Safe | no open advisory on the version you would pin | OSV |
   | Healthy | more than one maintainer, no red flag in its Scorecard | OpenSSF Scorecard |
   | License | MIT, Apache-2.0, BSD or alike; GPL or AGPL needs the user's yes | deps.dev |
   | Light | few packages pulled in; code for the browser fits the size target | deps.dev dependencies, Bundlephobia |
   | Supported | the runtime or database gets fixes well past the ship date | endoflife.date |
   | Used | downloads or dependents steady or rising | the registry |

4. **Take the lightest one that passes.** A tie goes to what the team already runs.
5. **Record it** in `ARCHITECTURE.md` under Decisions: name, version, license, what it was chosen over and the date you
   checked.

## Ask the data

No key or browser needed:

```bash
curl https://api.deps.dev/v3/systems/npm/packages/<name>/versions/<version>
curl https://api.deps.dev/v3/systems/npm/packages/<name>/versions/<version>:dependencies
curl https://api.deps.dev/v3/projects/github.com%2F<owner>%2F<repo>
curl -d '{"package":{"name":"<name>","ecosystem":"npm"},"version":"<version>"}' https://api.osv.dev/v1/query
curl https://endoflife.date/api/<product>.json
```

In order: release date, license and advisories; everything it pulls in; the project's Scorecard when it has one; known
vulnerabilities; support dates. deps.dev also takes `pypi`, `go`, `maven`, `cargo`, `nuget` and `rubygems`, with
dependency lists for npm, PyPI, Cargo and Maven. OSV's names are `PyPI`, `Go`, `Maven`, `crates.io`, `NuGet`,
`RubyGems` and `Packagist`.

## Sources

A survey says what people use and would use again, not what fits. The quality targets decide that.

| Language or area | What people use | Look a package up |
|---|---|---|
| Any | [Stack Overflow survey](https://survey.stackoverflow.co/), [Thoughtworks Radar](https://www.thoughtworks.com/radar), [JetBrains ecosystem report](https://devecosystem-2025.jetbrains.com/) | [deps.dev](https://deps.dev), [OSV](https://osv.dev), [Scorecard](https://scorecard.dev), [endoflife.date](https://endoflife.date) |
| JavaScript, TypeScript, CSS | [State of JS](https://2026.stateofjs.com/en-US), [State of CSS](https://2026.stateofcss.com/en-US) | the npm registry; size on [Bundlephobia](https://bundlephobia.com) and [Packagephobia](https://packagephobia.com) |
| Python | [Python Developers Survey](https://lp.jetbrains.com/python-developers-survey-2024/) | [PyPI](https://pypi.org), [PyPI Stats](https://pypistats.org) |
| Go | [Go Developer Survey](https://go.dev/blog/survey2025) | [pkg.go.dev](https://pkg.go.dev) |
| Rust | [Blessed.rs](https://blessed.rs), a hand-picked list | [crates.io](https://crates.io) |
| Java, Kotlin | | [Maven Central](https://central.sonatype.com) |
| PHP | | [Packagist](https://packagist.org) |
| .NET | | [NuGet](https://www.nuget.org) |
| Ruby | [Ruby Toolbox](https://www.ruby-toolbox.com) | [RubyGems](https://rubygems.org) |
| Dart, Flutter | | [pub.dev](https://pub.dev) |
| React Native | | [React Native Directory](https://reactnative.directory) |
| Swift | | [Swift Package Index](https://swiftpackageindex.com) |
| Infrastructure | [CNCF projects](https://www.cncf.io/projects/): graduated means mature | |

The survey links are the latest editions found in December 2026; use a newer one when it is out. Bundlephobia and
Packagephobia turn automated visits away, so open them in a browser.
