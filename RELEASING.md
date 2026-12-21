# Releasing

Releases are made by hand from this checklist. There is no release automation on purpose: with one
maintainer and few releases, a checklist that is followed is more reliable than a pipeline that has
never been run.

A release is a git tag (`v0.9.0`) plus a GitHub release with three jars attached: the library, its
sources and its Javadoc. Publishing to Maven Central is not done yet.

The examples use 0.9.0; replace it with the version being released. Commands run from the repo root
in bash unless stated.

## Versioning

- [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The public API is the exported
  package `io.github.overnighthrv`.
- Before 1.0.0, breaking changes are allowed, but each one is listed in `CHANGELOG.md` under
  "Changed" or "Removed".
- The version lives in one place: `version = ...` in `java/build.gradle.kts`.

## Before the release

1. Start from an up-to-date `main` with a clean working tree:

   ```bash
   git switch main && git pull --ff-only
   git status --short   # must print nothing
   ```

2. Check that CI is green for this commit on GitHub (Actions tab): the Java 17 build, the tests on
   Java 21 and 25, and the Python reference job.

3. Check that the golden files are up to date:

   ```bash
   cd reference && python -m pytest -q && cd ..
   ```

   `tests/test_golden.py` regenerates every golden file in memory and compares it with the
   committed one by value. Running `python -m overnight_hrv.golden` and `git diff golden/` also
   works, but on another platform the diff can show last-bit differences in floating-point numbers
   that are not real changes; discard those with `git restore golden/`.

4. Once japicmp is set up: run the API comparison against the previous release and make sure every
   reported break is listed in the changelog. It is report-only and does not fail the build.

## Make the release

5. Set the release version in `java/build.gradle.kts`: `0.9.0-SNAPSHOT` becomes `0.9.0`.

6. Update `CHANGELOG.md`:
   - Rename `## [Unreleased]` to `## [0.9.0] - 2026-12-28` (today's date).
   - Add a new empty `## [Unreleased]` above it.
   - Add or update the compare links at the bottom of the file:

     ```markdown
     [Unreleased]: https://github.com/HaoZhangSid/overnight-hrv/compare/v0.9.0...HEAD
     [0.9.0]: https://github.com/HaoZhangSid/overnight-hrv/releases/tag/v0.9.0
     ```

     For later releases the version link is `compare/v0.9.0...v1.0.0`.

7. Build on JDK 17 from a clean state:

   ```bash
   cd java && ./gradlew clean build && cd ..
   ```

   `build` also runs the formatting check, the Javadoc lint and the tests.

8. Inspect the jars in `java/build/libs/`. The `jar` tool comes from whatever JDK is on `PATH`;
   any JDK 9 or newer works.

   ```bash
   cd java/build/libs
   jar --describe-module --file overnight-hrv-0.9.0.jar   # io.github.overnighthrv, exports io.github.overnighthrv
   jar tf overnight-hrv-0.9.0.jar | grep module-info.class
   jar tf overnight-hrv-0.9.0-sources.jar | head
   jar tf overnight-hrv-0.9.0-javadoc.jar | grep -c '\.html$'   # must be well above zero
   cd -
   ```

9. Commit the release and push only the commit, not a tag yet:

   ```bash
   git add java/build.gradle.kts CHANGELOG.md
   git commit -m "Release 0.9.0"
   git push origin main
   ```

   Why not `git push --atomic origin main v0.9.0`: the release commit itself has not been through
   CI yet, and a pushed tag must never move. So the commit goes first and the tag only follows once
   CI has passed on exactly that commit.

10. Wait for CI to be green on the release commit:

    ```bash
    gh run list --commit "$(git rev-parse HEAD)"
    gh run watch    # pick the CI run for that commit
    ```

    If it fails, fix the problem in a new commit (the release commit is already pushed, so do not
    amend it), rebuild the jars (step 7 and 8) and wait for CI again. Tag the commit that passed.

11. Create the annotated tag on the commit that passed CI and push it. Annotated tags record who
    released it and when:

    ```bash
    git tag -a v0.9.0 -m "overnight-hrv 0.9.0" <commit-that-passed>
    git push origin v0.9.0
    ```

12. Create the GitHub release from the tag. Put the CHANGELOG section for 0.9.0 (without its
    heading) in a temporary file, so no stray notes file is left in the repo, and attach the
    three jars:

    ```bash
    notes="$(mktemp)"
    $EDITOR "$notes"   # paste the 0.9.0 section of CHANGELOG.md
    gh release create v0.9.0 --verify-tag --title "0.9.0" --notes-file "$notes" \
      java/build/libs/overnight-hrv-0.9.0.jar \
      java/build/libs/overnight-hrv-0.9.0-sources.jar \
      java/build/libs/overnight-hrv-0.9.0-javadoc.jar
    rm "$notes"
    ```

    The GitHub web page (Releases, "Draft a new release") works just as well.

13. Start the next development version: after 0.9.0 the plan is 1.0.0, so set
    `version = "1.0.0-SNAPSHOT"` in `java/build.gradle.kts`, check that `CHANGELOG.md` has the empty
    `## [Unreleased]` section, then:

    ```bash
    git commit -am "Start 1.0.0 development"
    git push origin main
    ```

## Check the published release

Download the main jar from the release page into an empty folder and check it is the module you
expect:

```bash
jar --describe-module --file overnight-hrv-0.9.0.jar
```

For a fuller check, compile a one-class consumer whose `module-info.java` says
`requires io.github.overnighthrv;` against the jar with
`javac --module-path overnight-hrv-0.9.0.jar -d out $(find src -name '*.java')`.

## If something goes wrong

- Before the tag is pushed: fix the problem in a new commit on `main` and continue from step 10.
  A tag that exists only locally can be removed with `git tag -d v0.9.0`. Never amend or force-push
  a commit that is already on `main`.
- After the tag is pushed: never move or delete it. Someone may already have the jar. Fix the
  problem on `main` and release a patch version (0.9.1) with a changelog entry that says what was
  wrong. A broken GitHub release can be marked as such in its notes; do not replace its jars.
