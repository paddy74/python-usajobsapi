# CHANGELOG

<!-- version list -->

## v2.0.0 (2026-12-19)

### Bug Fixes

- Parse null collection fields from the Historic JOA API
  ([`c65fa6c`](https://github.com/paddy74/python-usajobsapi/commit/c65fa6c9bb8ad0d612ab2deef6f47377c7e4e21b))

- Pass ssl_verify to HTTP requests
  ([`87448e9`](https://github.com/paddy74/python-usajobsapi/commit/87448e9e4fd20f91daff43890ecc2367a41b6af0))

- Tolerate blank response bools and decode tokens once
  ([`3f10682`](https://github.com/paddy74/python-usajobsapi/commit/3f106822ba53d4ca56f6d0a55367d6dad5599a68))

- Warn when Job Search paging reaches the 10,000-result cap
  ([`443955c`](https://github.com/paddy74/python-usajobsapi/commit/443955c98d61decde1b80fc267851544a99726c6))

- **cli**: Read credentials from the environment and remove dead code
  ([`47296b7`](https://github.com/paddy74/python-usajobsapi/commit/47296b7346975fd7b2be1131802542066914d585))

### Build System

- Complete package metadata and trim the sdist
  ([`5216b59`](https://github.com/paddy74/python-usajobsapi/commit/5216b59a6065af3d5e1ec340a43f9883c330bd4a))

### Chores

- Block creating or pushing claude/* branches
  ([`78ec14d`](https://github.com/paddy74/python-usajobsapi/commit/78ec14d3f46e6d3731dd914118f30ef2b107d390))

- Remove dead Discussions link from issue form
  ([`0b8b46c`](https://github.com/paddy74/python-usajobsapi/commit/0b8b46c50884817c22fecbd7d9372a8d64c48ffc))

### Continuous Integration

- Check pushes locally and block fast-forward promotions
  ([`f9a4486`](https://github.com/paddy74/python-usajobsapi/commit/f9a4486eeab728285e3be41540ed84aa0d34baf4))

- Enforce commit and merge rules from AGENTS.md
  ([`4fbf187`](https://github.com/paddy74/python-usajobsapi/commit/4fbf187eab484f67958a3750a214f16d16ab80a9))

- Gate releases on tests, redeploy docs, harden workflows
  ([`a2094ee`](https://github.com/paddy74/python-usajobsapi/commit/a2094eea62fbd7781ab064ccbbe68c3443ed30c6))

- Replace Renovate with Dependabot version updates
  ([`43f893e`](https://github.com/paddy74/python-usajobsapi/commit/43f893e4c2e9bb493c72307e86780fc366cd2723))

- Restore Codecov reporting and set 80% status targets
  ([`80cff7d`](https://github.com/paddy74/python-usajobsapi/commit/80cff7d48c1f08af089756168bfa8b057c89c7cd))

- Run CI on dev branches and harden workflows
  ([`68959a1`](https://github.com/paddy74/python-usajobsapi/commit/68959a18fe39a5b541bdc9d81ded25aa12e71aba))

- Run tests when the lock file or CI setup changes
  ([`13479c7`](https://github.com/paddy74/python-usajobsapi/commit/13479c775a5594e5458345e4600d0a7e48100aad))

### Documentation

- Back-merge main whenever it has commits dev lacks
  ([`77cd674`](https://github.com/paddy74/python-usajobsapi/commit/77cd674f22432a8a7fd99e86354961d781d5dcfe))

- Fetch main before the back-merge check and print only a count
  ([`c9787c2`](https://github.com/paddy74/python-usajobsapi/commit/c9787c217cd12ca034f6263ef9bce6f99d02bd75))

- Fix "Edit on GitHub" links
  ([`cbb1994`](https://github.com/paddy74/python-usajobsapi/commit/cbb1994b48305bb06527fcc094f87fae058fae12))

- Fix README links and typos, add no-credential examples
  ([`5a9b41a`](https://github.com/paddy74/python-usajobsapi/commit/5a9b41a494a435a328718fa59ac2cb6825da330b))

- Note that WhoMayApply All and Status need authorization
  ([`131a990`](https://github.com/paddy74/python-usajobsapi/commit/131a990b87bdeedc7095ec66ab9c629f790395c1))

- Tighten Search parameter docs and README accuracy
  ([`3f62a45`](https://github.com/paddy74/python-usajobsapi/commit/3f62a4541129207099912b2c4b4f973e85cbad2b))

### Features

- Accept API parameter names for Historic JOA queries
  ([`4750243`](https://github.com/paddy74/python-usajobsapi/commit/475024385747921bb3ef88ec78784db6009a584a))

- Align Search parameters with the live API
  ([`a9705be`](https://github.com/paddy74/python-usajobsapi/commit/a9705bec0917fd80914886a74a1abbaa8d9391c2))

- Let type checkers accept Search parameter field names
  ([`c3a9777`](https://github.com/paddy74/python-usajobsapi/commit/c3a97777210ab20104cdbd885c3d559832e11a9a))

- Match Search response models to live data
  ([`92b4db2`](https://github.com/paddy74/python-usajobsapi/commit/92b4db2f7bc04bc61f74f978d1aac9caed201403))

- Stop Job Search paging at the API's 10,000-result limit
  ([`2f07e4a`](https://github.com/paddy74/python-usajobsapi/commit/2f07e4ad82ab064a8c516e169b71a48be6e509f2))

- Use consistent names in the Search models
  ([`1875433`](https://github.com/paddy74/python-usajobsapi/commit/1875433a474858e5fd485baaf285ea74350ce04e))

### Refactoring

- Remove deprecated names
  ([`5dd32c3`](https://github.com/paddy74/python-usajobsapi/commit/5dd32c33ff00f75ad1edf42db12b835c7b3e1f03))

- Simplify endpoint constants, helpers and the client
  ([`1a6f3ae`](https://github.com/paddy74/python-usajobsapi/commit/1a6f3ae946c9f5b014bf9bf7ca83e2218d6e12b1))

### Testing

- Let exported variables override .env values
  ([`5e10b2f`](https://github.com/paddy74/python-usajobsapi/commit/5e10b2f15e1bc39bfd537ea4a9ce533f70f8e72a))

- Mark live API tests and remove duplicate tests
  ([`462db65`](https://github.com/paddy74/python-usajobsapi/commit/462db651e3371373033fbd459aefe8b4e342003f))

### Breaking Changes

- JobLocation.country_code, state_code and code, and JobGrade.current_grade are removed; use
  country_name and state_name.

- Next_token() and PagingMeta.continuation_token return the URL-encoded token as the API sent it, no
  longer decoded.

- The endpoint METHOD attribute is removed and PATH is a class variable. USAJobsClient._request
  takes no method argument.


## v1.1.0 (2026-12-13)

### Bug Fixes

- Correct search param validation and historic JOA parsing
  ([`09131cc`](https://github.com/paddy74/python-usajobsapi/commit/09131cc84adde54889dae3681b7cce4b59315be0))

### Build System

- Require Python 3.14
  ([`91ddc45`](https://github.com/paddy74/python-usajobsapi/commit/91ddc4567836a77fb0ce7dc2fe3bed5f9465068c))

### Chores

- Add git rules to AGENTS.md
  ([`48b4200`](https://github.com/paddy74/python-usajobsapi/commit/48b420019419ada60eda4e778a2bc8a433b93ec8))

- Apply ruff check fixes
  ([`082597a`](https://github.com/paddy74/python-usajobsapi/commit/082597adc95e9ae2c53bfd929093a9fd564ce2ee))

- Block .env reads by claude
  ([`89047bd`](https://github.com/paddy74/python-usajobsapi/commit/89047bdc7f3bf969cf16d95b7964e7aacfbcd763))

- **deps**: Upgrade dependencies
  ([`713a12d`](https://github.com/paddy74/python-usajobsapi/commit/713a12dbdf7d1e0dbaa85c3571febfbc87f7912f))

- **deps**: Upgrade dependeny locks
  ([`6809b6e`](https://github.com/paddy74/python-usajobsapi/commit/6809b6e85b2b6bf9e0870dd8b7dcdc2669e40511))

### Features

- Add search response fields, codelist enums and clearer errors
  ([`9adb345`](https://github.com/paddy74/python-usajobsapi/commit/9adb345d4dd9140a7b3cd8b98d73537daeb121af))

### Testing

- Add integration tests against live api
  ([#41](https://github.com/paddy74/python-usajobsapi/pull/41),
  [`145d383`](https://github.com/paddy74/python-usajobsapi/commit/145d383d373ca03ade05e79d41cc9443cd88b72d))

- Create integration tests ([#41](https://github.com/paddy74/python-usajobsapi/pull/41),
  [`145d383`](https://github.com/paddy74/python-usajobsapi/commit/145d383d373ca03ade05e79d41cc9443cd88b72d))


## v1.0.3 (2026-04-08)

### Bug Fixes

- Correct majorduties rtype, datetime normalization to date, and update quickstart examples
  ([#40](https://github.com/paddy74/python-usajobsapi/pull/40),
  [`46405cf`](https://github.com/paddy74/python-usajobsapi/commit/46405cf295a3c692b30f7b42128dcc2e610af9b1))

### Chores

- Update cspell words
  ([`7f2fd6a`](https://github.com/paddy74/python-usajobsapi/commit/7f2fd6a24832d503bcbfae9833af9c52f06e93f2))

- **deps**: Lock file maintenance ([#33](https://github.com/paddy74/python-usajobsapi/pull/33),
  [`0a5181a`](https://github.com/paddy74/python-usajobsapi/commit/0a5181a094fe412174000459fed69075b6c751af))

- **deps**: Lock file maintenance ([#32](https://github.com/paddy74/python-usajobsapi/pull/32),
  [`9a4eb7f`](https://github.com/paddy74/python-usajobsapi/commit/9a4eb7fe2a5859c7439900e2c1495211e996c346))

- **deps**: Lock file maintenance ([#28](https://github.com/paddy74/python-usajobsapi/pull/28),
  [`6b80001`](https://github.com/paddy74/python-usajobsapi/commit/6b80001a005cf8fbee4bebc9d5ef6b0d9ff4b44e))

- **deps**: Lock file maintenance ([#24](https://github.com/paddy74/python-usajobsapi/pull/24),
  [`3245b78`](https://github.com/paddy74/python-usajobsapi/commit/3245b78659ef0087785ded34ec7187475b22f09f))

- **deps**: Lock file maintenance ([#23](https://github.com/paddy74/python-usajobsapi/pull/23),
  [`805e051`](https://github.com/paddy74/python-usajobsapi/commit/805e051381044f7208e2ed5d0640af0ce0b3128a))

- **deps**: Update actions/checkout to v6
  ([#31](https://github.com/paddy74/python-usajobsapi/pull/31),
  [`d350803`](https://github.com/paddy74/python-usajobsapi/commit/d3508032ad1f15aa4563cb63d4792e36c7ff575f))

- **deps**: Update actions/configure-pages action to v5
  ([#27](https://github.com/paddy74/python-usajobsapi/pull/27),
  [`8b9a36d`](https://github.com/paddy74/python-usajobsapi/commit/8b9a36da5cc686e3e5b9f67c95e2f58a5e01996d))

- **deps**: Update astral-sh/ruff-pre-commit to v0.14.10
  ([#29](https://github.com/paddy74/python-usajobsapi/pull/29),
  [`be56eb3`](https://github.com/paddy74/python-usajobsapi/commit/be56eb3702709d6655351667fe4cf79852a9a10a))

- **deps**: Update dependency uv to ~=0.9.13
  ([#25](https://github.com/paddy74/python-usajobsapi/pull/25),
  [`d722733`](https://github.com/paddy74/python-usajobsapi/commit/d722733c5e7612c1cbf3ea517b63241a186b488b))

- **deps**: Update pre-commit hook astral-sh/ruff-pre-commit to v0.14.7
  ([#26](https://github.com/paddy74/python-usajobsapi/pull/26),
  [`eda4834`](https://github.com/paddy74/python-usajobsapi/commit/eda483402e7ac8b4e8bc2599b124f231328ab604))

- **deps**: Update pre-commit hook detachhead/basedpyright-prek-mirror to v1.36.1
  ([#30](https://github.com/paddy74/python-usajobsapi/pull/30),
  [`6e3c598`](https://github.com/paddy74/python-usajobsapi/commit/6e3c59897fca753f8bbcafc71f3a34b6ef2025cf))

### Continuous Integration

- Explicitly call mkdocs nav module
  ([`4eed34f`](https://github.com/paddy74/python-usajobsapi/commit/4eed34fa8ae5ae68fa2c24393bd597aacf60bef7))

- Group renovatebot changes
  ([`9ddcb67`](https://github.com/paddy74/python-usajobsapi/commit/9ddcb6737320b33b2118392e24bb18d5e6481a01))

- Use prek and basedpyright
  ([`5d60a64`](https://github.com/paddy74/python-usajobsapi/commit/5d60a641f104bde0feba6aa5b9a3aec169c7d9ec))

### Documentation

- **fix**: Add missing details field to examples
  ([#40](https://github.com/paddy74/python-usajobsapi/pull/40),
  [`46405cf`](https://github.com/paddy74/python-usajobsapi/commit/46405cf295a3c692b30f7b42128dcc2e610af9b1))

- **fix**: Fix license badge in README
  ([`fcc3afd`](https://github.com/paddy74/python-usajobsapi/commit/fcc3afd4d0d3cf460e8c7438a7c1d875a754d2a0))

### Refactoring

- Address minor ruff warnings
  ([`265c8bd`](https://github.com/paddy74/python-usajobsapi/commit/265c8bdf5bcbdd78189e7012ea49567f268a9761))


## v1.0.2 (2025-11-05)

### Bug Fixes

- **ci**: Disable renovate postUpgradeTasks
  ([`d9bd0b9`](https://github.com/paddy74/python-usajobsapi/commit/d9bd0b93a3c6c9c46d86a82328b63495122948ea))


## v1.0.1 (2025-10-13)

### Bug Fixes

- **ci**: Use patch releases for fix,build,perf tags
  ([`c3e1df7`](https://github.com/paddy74/python-usajobsapi/commit/c3e1df796bd25c6d4523f3b1b54604b859e61d7c))

### Build System

- **deps**: Upgrade dependencies
  ([`aa48153`](https://github.com/paddy74/python-usajobsapi/commit/aa481532b8ea5841d678226c763054edf24df9a9))

- **deps**: Use external dist of mkdocs-extrafiles
  ([`9675c6b`](https://github.com/paddy74/python-usajobsapi/commit/9675c6bfa2539bfd4e9957d8145c00b450fde652))


## v1.0.0 (2025-10-09)

### Features

- Commit version 1.0.0
  ([`5487c07`](https://github.com/paddy74/python-usajobsapi/commit/5487c0723e5aa796d0b1a5580ce2b13978ed2ce8))


## v0.3.0 (2025-10-09)

### Chores

- **ci**: Show renovate confidence badges in PRs
  ([`e4601b0`](https://github.com/paddy74/python-usajobsapi/commit/e4601b09560a84c3f4aaeaf2ca1003680416f727))

### Continuous Integration

- Configure renovatebot
  ([`9c1f3fc`](https://github.com/paddy74/python-usajobsapi/commit/9c1f3fc12179afdcce191ad549e590c3e75a276c))

- Define codecov config file
  ([`77dc1f8`](https://github.com/paddy74/python-usajobsapi/commit/77dc1f8e05b43b4a3ec1103cb2abc90b99f22450))

- Replace check-json hook with check-json5
  ([`dae5e58`](https://github.com/paddy74/python-usajobsapi/commit/dae5e58336ecda771a687b70a081c9bcc55ec23e))

- Trigger patch release for fix,build,perf commits
  ([`3f856d5`](https://github.com/paddy74/python-usajobsapi/commit/3f856d58cbc84f13f9b4405380eace875356df8f))

- Trigger patch releases on renovatebot user deps upgrades
  ([`be09249`](https://github.com/paddy74/python-usajobsapi/commit/be09249f25ce7a38017fece88a90e931abed82d0))

- **fix**: Add missing checkout to paths-filter
  ([`9b82077`](https://github.com/paddy74/python-usajobsapi/commit/9b820779040dee07150ba284a73f10f7f2fa79d7))

- **fix**: Fix nested ci ref to secrets.CODECOV_TOKEN
  ([`72813f7`](https://github.com/paddy74/python-usajobsapi/commit/72813f7dccf384275f3e980afd83cf6a4e8c3725))

- **tests**: Add coverage reports and upload to codecov
  ([#15](https://github.com/paddy74/python-usajobsapi/pull/15),
  [`b76f614`](https://github.com/paddy74/python-usajobsapi/commit/b76f6143afcaceb7f15d1309de32fcdb29fcf50c))

### Documentation

- Supplement project property documents
  ([#18](https://github.com/paddy74/python-usajobsapi/pull/18),
  [`334c1b3`](https://github.com/paddy74/python-usajobsapi/commit/334c1b38dd6135a2f5cdb67a0046a5086da0777e))

- **core**: Document with mkdocs and github pages
  ([#14](https://github.com/paddy74/python-usajobsapi/pull/14),
  [`64ed1dc`](https://github.com/paddy74/python-usajobsapi/commit/64ed1dc3826847b54738f8e0e94541259d2145c9))

- **fix**: Fix and cleanup documentation
  ([#21](https://github.com/paddy74/python-usajobsapi/pull/21),
  [`f1629f0`](https://github.com/paddy74/python-usajobsapi/commit/f1629f0bdf963e65498058456a97bbe1d6719949))

### Features

- Implement command line executable ([#22](https://github.com/paddy74/python-usajobsapi/pull/22),
  [`dc12a44`](https://github.com/paddy74/python-usajobsapi/commit/dc12a44d93040efddc460b1da3a56c783063f12b))


## v0.2.0 (2025-09-30)

### Features

- **api**: Support the job search api endpoint
  ([#9](https://github.com/paddy74/python-usajobsapi/pull/9),
  [`1295a3e`](https://github.com/paddy74/python-usajobsapi/commit/1295a3eb3b00c26c90f91e80e271fab14c10eedb))


## v0.1.0 (2025-09-26)

### Features

- **api**: Support the historic joa api endpoint
  ([#12](https://github.com/paddy74/python-usajobsapi/pull/12),
  [`02ea27b`](https://github.com/paddy74/python-usajobsapi/commit/02ea27b2cb1b65b95b78c22604cc16832b834eb0))


## v0.0.1 (2025-09-22)

- Initial Release
