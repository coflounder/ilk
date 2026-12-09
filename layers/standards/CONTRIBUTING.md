What this layer wants from a proposal:

  - A change to the standards' text is a change for every repository that adopts
    them. Say what went wrong without it: the code an agent wrote, and the line of
    the standards it was following or missing.
  - If `standards.retired-names` fired on a line that had to keep the old name, show
    the line. "Allowed in" exists for that case; if it could not express the path,
    the shape of what was missing is the proposal.
  - If a migration could not be described with `system:` and `retires:` (it spans two
    repositories, or the old way is a pattern rather than a set of paths), describe
    it. That is a limit of the check, not a bug in your plan.

Run `ilk layer test layers/standards` and `sh layers/standards/test/run.sh` before
opening the pull request.
