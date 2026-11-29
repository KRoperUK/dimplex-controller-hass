# Changelog

## [4.7.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.6.0...v4.7.0) (2026-11-29)


### Features

* add a setback climate preset ([#373](https://github.com/KRoperUK/dimplex-controller-hass/issues/373)) ([d1f6710](https://github.com/KRoperUK/dimplex-controller-hass/commit/d1f67101e884087fef2479d0c8692bcf18ab74af))
* fall back to live BoostDuration for external boosts ([#358](https://github.com/KRoperUK/dimplex-controller-hass/issues/358)) ([f57cdb2](https://github.com/KRoperUK/dimplex-controller-hass/commit/f57cdb24fff6556582a2ce6e44457399fd0fed3e))
* set the cylinder target from the water heater ([#374](https://github.com/KRoperUK/dimplex-controller-hass/issues/374)) ([a7649af](https://github.com/KRoperUK/dimplex-controller-hass/commit/a7649af2afc4583dcdda64d8ecfd827c01a1b5d1))


### Bug Fixes

* assume UTC for naive LastTelemDate ([#359](https://github.com/KRoperUK/dimplex-controller-hass/issues/359)) ([e6e2895](https://github.com/KRoperUK/dimplex-controller-hass/commit/e6e289536e082fab1bd2f282bbb46624f5e95463))
* **deps:** require dimplex-controller 0.17.3 for tz-aware LastTelemDate ([#361](https://github.com/KRoperUK/dimplex-controller-hass/issues/361)) ([202c922](https://github.com/KRoperUK/dimplex-controller-hass/commit/202c922d0323abb0ccf2f7bba81351ae9431825f))
* keep setback on or off when its target temperature changes ([#369](https://github.com/KRoperUK/dimplex-controller-hass/issues/369)) ([ba1d0c8](https://github.com/KRoperUK/dimplex-controller-hass/commit/ba1d0c897442af8c3abc89cbe1dd43a51c5f0b69))
* re-enable Last telemetry that an earlier release disabled ([#371](https://github.com/KRoperUK/dimplex-controller-hass/issues/371)) ([c845c1c](https://github.com/KRoperUK/dimplex-controller-hass/commit/c845c1c18ddb6f3740b4877206e03002187959a5))
* read firmware-28 Manual (bit 64) as manual in the operating mode select ([#368](https://github.com/KRoperUK/dimplex-controller-hass/issues/368)) ([d08d92e](https://github.com/KRoperUK/dimplex-controller-hass/commit/d08d92e76685673bb848705e0598a2ea3c34f3ea))
* resolve lib version off the event loop ([#355](https://github.com/KRoperUK/dimplex-controller-hass/issues/355)) ([2fcdc15](https://github.com/KRoperUK/dimplex-controller-hass/commit/2fcdc1573422c990760116cd66a0c71efeb80f8a))
* restore Manual when turning a heater on from frost protection ([#372](https://github.com/KRoperUK/dimplex-controller-hass/issues/372)) ([99be378](https://github.com/KRoperUK/dimplex-controller-hass/commit/99be37898ed74afeb0d20d50c8d6ba13e92c4b26))
* step QRad targets in whole degrees like the official app ([#370](https://github.com/KRoperUK/dimplex-controller-hass/issues/370)) ([4dde739](https://github.com/KRoperUK/dimplex-controller-hass/commit/4dde7398b918ef44408b8f2896f970bd39ffcf0c))
* warn once per energy suppression episode ([#356](https://github.com/KRoperUK/dimplex-controller-hass/issues/356)) ([4e26f7b](https://github.com/KRoperUK/dimplex-controller-hass/commit/4e26f7b0860d4152e4398b25f5bc4e8e7cb4c1ed))

## [4.6.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.5.0...v4.6.0) (2026-11-03)


### Features

* add saved-profile picker and readback for heaters ([#341](https://github.com/KRoperUK/dimplex-controller-hass/issues/341)) ([0954cf4](https://github.com/KRoperUK/dimplex-controller-hass/commit/0954cf421b0250dcfe1ddcb6821f602c82cd48bc))

## [4.5.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.4.1...v4.5.0) (2026-11-03)


### Features

* add hygiene frequency select for cylinders ([#338](https://github.com/KRoperUK/dimplex-controller-hass/issues/338)) ([04c16d3](https://github.com/KRoperUK/dimplex-controller-hass/commit/04c16d3a88bbf8631bc66c2a5d8c0ac72de8c1c1))

## [4.4.1](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.4.0...v4.4.1) (2026-11-03)


### Bug Fixes

* APK-parity schedule and hot-water improvements ([#337](https://github.com/KRoperUK/dimplex-controller-hass/issues/337)) ([e89bdc9](https://github.com/KRoperUK/dimplex-controller-hass/commit/e89bdc9dfc65289203ac0e84bbe1892c9e727bfe))
* fetch the active timer profile for schedule periods ([#329](https://github.com/KRoperUK/dimplex-controller-hass/issues/329)) ([d3fbcd6](https://github.com/KRoperUK/dimplex-controller-hass/commit/d3fbcd6bc2a09fac47b3d1a1c2f6b24de95c9063))

## [4.4.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.3.0...v4.4.0) (2026-11-01)


### Features

* add schedule-profile select for timer heaters ([2c8979e](https://github.com/KRoperUK/dimplex-controller-hass/commit/2c8979eead2e6d3dea1f399a16c85dc9ce2571cb))
* add schedule-profile select for timer heaters ([6fec43e](https://github.com/KRoperUK/dimplex-controller-hass/commit/6fec43ebc09fb407452d5acbc10e4f664758bc43)), closes [#314](https://github.com/KRoperUK/dimplex-controller-hass/issues/314)
* apply saved heating profiles to appliance timers ([#324](https://github.com/KRoperUK/dimplex-controller-hass/issues/324)) ([d91e945](https://github.com/KRoperUK/dimplex-controller-hass/commit/d91e945a6f1b2d8a0570fdf13577dfee4271daef))
* include per-appliance timer schedule in diagnostics ([764733d](https://github.com/KRoperUK/dimplex-controller-hass/commit/764733d7dc2432a04ce3de5317308a07ed7c7a5e))
* include per-appliance timer schedule in diagnostics ([db236ae](https://github.com/KRoperUK/dimplex-controller-hass/commit/db236ae18232845423c2a2920ce5fe24574be0de)), closes [#313](https://github.com/KRoperUK/dimplex-controller-hass/issues/313)
* **tranche-6:** expose the state Home Assistant cannot see ([#321](https://github.com/KRoperUK/dimplex-controller-hass/issues/321)) ([de89050](https://github.com/KRoperUK/dimplex-controller-hass/commit/de89050976b36415a417c2e3f5777de0f567ae99))


### Bug Fixes

* a transient auth failure must not force a re-login ([be28cf2](https://github.com/KRoperUK/dimplex-controller-hass/commit/be28cf29926a7a034eafa64aada0607fb7e7dab1))
* **deps:** require dimplex-controller 0.15.1 ([9ecc41f](https://github.com/KRoperUK/dimplex-controller-hass/commit/9ecc41fb1661cfc4899f9062284d57c547d4a59b))
* **deps:** require dimplex-controller 0.15.1 ([08a0a00](https://github.com/KRoperUK/dimplex-controller-hass/commit/08a0a00ef28d8bde75d54656f904622181cf989e)), closes [#308](https://github.com/KRoperUK/dimplex-controller-hass/issues/308)
* derive climate mode, action and preset from live ApplianceModes ([#319](https://github.com/KRoperUK/dimplex-controller-hass/issues/319)) ([51753df](https://github.com/KRoperUK/dimplex-controller-hass/commit/51753dff7aa1d7ec60a2cbdbab379076c75e4251))
* do not auto-approve major Dependabot bumps ([c236cff](https://github.com/KRoperUK/dimplex-controller-hass/commit/c236cff21b0aaa26ef44057c872ae5d4f65ab2b1)), closes [#289](https://github.com/KRoperUK/dimplex-controller-hass/issues/289)
* fail the CI gate when the changes job fails ([a095039](https://github.com/KRoperUK/dimplex-controller-hass/commit/a09503999ed488cd82a32e72aea29db1dfffc409)), closes [#286](https://github.com/KRoperUK/dimplex-controller-hass/issues/286)
* fetch both ends of the commit range in CI ([801068b](https://github.com/KRoperUK/dimplex-controller-hass/commit/801068b0aad03dfe7456779d7964e64851bb86e0)), closes [#288](https://github.com/KRoperUK/dimplex-controller-hass/issues/288)
* import platform enums from the package root ([#326](https://github.com/KRoperUK/dimplex-controller-hass/issues/326)) ([2384bef](https://github.com/KRoperUK/dimplex-controller-hass/commit/2384befbce493c9bcefec0fefc590bc70d872601))
* include requirements_dev.txt in the component path filter ([9a5c83d](https://github.com/KRoperUK/dimplex-controller-hass/commit/9a5c83d949665c107ff1ad1a39eab111ef01fc9a)), closes [#287](https://github.com/KRoperUK/dimplex-controller-hass/issues/287)
* lint-commits must fail on an empty commit range ([aec360f](https://github.com/KRoperUK/dimplex-controller-hass/commit/aec360f330eb5416f89daf4c7851a5fb7499df02)), closes [#288](https://github.com/KRoperUK/dimplex-controller-hass/issues/288)
* make the CI and repository gates actually gate ([90b130a](https://github.com/KRoperUK/dimplex-controller-hass/commit/90b130a426cfd00e7829f8d324eb19e683b9bdf1))
* migrate schema validation to probatio ([#305](https://github.com/KRoperUK/dimplex-controller-hass/issues/305)) ([ceaf299](https://github.com/KRoperUK/dimplex-controller-hass/commit/ceaf2995a56f7db5a8d95fa1c55b00f211c8b1ef)), closes [#304](https://github.com/KRoperUK/dimplex-controller-hass/issues/304)
* persist refreshed tokens when the poll fails ([1d854c1](https://github.com/KRoperUK/dimplex-controller-hass/commit/1d854c1bca1613b6626dad7759bd38d5877e9b9d))
* read Quantum schedule profile from StatusTwo ([90e1b88](https://github.com/KRoperUK/dimplex-controller-hass/commit/90e1b88d7def0e54596e000fe267f717a3a34617))
* read Quantum schedule profile from StatusTwo ([2381800](https://github.com/KRoperUK/dimplex-controller-hass/commit/238180072b73eebff2c743124ef2ff7a13bf46b5)), closes [#312](https://github.com/KRoperUK/dimplex-controller-hass/issues/312)
* survive a flaky cloud without losing credentials ([f5d6228](https://github.com/KRoperUK/dimplex-controller-hass/commit/f5d622864a15b63c31172e7d67652aeb27e8ae10))
* **tranche-2:** energy data reflects reality ([#318](https://github.com/KRoperUK/dimplex-controller-hass/issues/318)) ([186ca38](https://github.com/KRoperUK/dimplex-controller-hass/commit/186ca3831beaa9ad08433138a0e015d5d3d5fcb3))
* **tranche-5:** actions and entities stop lying ([#320](https://github.com/KRoperUK/dimplex-controller-hass/issues/320)) ([599cddf](https://github.com/KRoperUK/dimplex-controller-hass/commit/599cddf1397f1e43d5662b6ba39a547c3cc75251))

## [4.3.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.2.0...v4.3.0) (2026-10-18)


### Features

* **energy:** publish the unheld lifetime total and warn on a suppressed drop ([#262](https://github.com/KRoperUK/dimplex-controller-hass/issues/262)) ([04cdadb](https://github.com/KRoperUK/dimplex-controller-hass/commit/04cdadb4004a685d2247a40099e7d8aa8e08ea60))
* **hot-water:** ASHW cylinder support — water heater, holiday and schedule ([#258](https://github.com/KRoperUK/dimplex-controller-hass/issues/258)) ([c504dac](https://github.com/KRoperUK/dimplex-controller-hass/commit/c504dac564c40a768fc1dc5a37cb902879042fed))
* **select:** per-appliance boost-duration select ([#253](https://github.com/KRoperUK/dimplex-controller-hass/issues/253)) ([ad555ca](https://github.com/KRoperUK/dimplex-controller-hass/commit/ad555ca9847bf44488afe46260fada2055108676)), closes [#252](https://github.com/KRoperUK/dimplex-controller-hass/issues/252)


### Bug Fixes

* **api:** report an unexpected payload with the field that failed ([#263](https://github.com/KRoperUK/dimplex-controller-hass/issues/263)) ([f215532](https://github.com/KRoperUK/dimplex-controller-hass/commit/f215532802aa66e51d7027bd79d159e04e083a5b))
* **api:** require dimplex-controller 0.15.0 and drop the ApplianceStatus shim ([#265](https://github.com/KRoperUK/dimplex-controller-hass/issues/265)) ([810f6db](https://github.com/KRoperUK/dimplex-controller-hass/commit/810f6db544bfb55dc6f0684bf60ce9ff9f4e9b20))
* **climate:** reject out-of-range temperatures, not just the 0xFF sentinel ([#255](https://github.com/KRoperUK/dimplex-controller-hass/issues/255)) ([bfa85f0](https://github.com/KRoperUK/dimplex-controller-hass/commit/bfa85f0e3730f3efa3a7f245fd148f75c11574a3))

## [4.2.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.1.1...v4.2.0) (2026-10-09)


### Features

* **services:** add dimplex.refresh action for an immediate poll ([#246](https://github.com/KRoperUK/dimplex-controller-hass/issues/246)) ([553956e](https://github.com/KRoperUK/dimplex-controller-hass/commit/553956ee47e6550fb5e143536ac3eaa5a1df4641)), closes [#245](https://github.com/KRoperUK/dimplex-controller-hass/issues/245)


### Bug Fixes

* **deps:** pin pytest-homeassistant-custom-component to the 2026.9.4 build ([#249](https://github.com/KRoperUK/dimplex-controller-hass/issues/249)) ([9e48918](https://github.com/KRoperUK/dimplex-controller-hass/commit/9e4891808f6ef6873f7d61ff87d652c6405d86d9))

## [4.1.1](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.1.0...v4.1.1) (2026-09-20)


### Bug Fixes

* restore the energy lifetime state class, and hold the total monotonic ([#229](https://github.com/KRoperUK/dimplex-controller-hass/issues/229)) ([4147c92](https://github.com/KRoperUK/dimplex-controller-hass/commit/4147c927ad436df36809a812b6c37d75ac0e43f9))

## [4.1.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.0.2...v4.1.0) (2026-09-18)


### Features

* **climate:** away duration and the cloud's real temperature range ([#169](https://github.com/KRoperUK/dimplex-controller-hass/issues/169)) ([bbab3ef](https://github.com/KRoperUK/dimplex-controller-hass/commit/bbab3efd2342c6a1f847c1b2d3b0ef797843f2ba)), closes [#163](https://github.com/KRoperUK/dimplex-controller-hass/issues/163)
* **climate:** control via the app's own setpoint and off endpoints ([#168](https://github.com/KRoperUK/dimplex-controller-hass/issues/168)) ([9e0ef56](https://github.com/KRoperUK/dimplex-controller-hass/commit/9e0ef56d9fe433b51f10cae8d05c3d84c0ff0d55)), closes [#149](https://github.com/KRoperUK/dimplex-controller-hass/issues/149) [#163](https://github.com/KRoperUK/dimplex-controller-hass/issues/163)
* **deps:** require dimplex-controller 0.13.0 for correct mode flags ([#167](https://github.com/KRoperUK/dimplex-controller-hass/issues/167)) ([59d63f7](https://github.com/KRoperUK/dimplex-controller-hass/commit/59d63f7f28278ce3517eb36bd5db619569cece98)), closes [#163](https://github.com/KRoperUK/dimplex-controller-hass/issues/163)
* give hot water cylinders a control surface ([#219](https://github.com/KRoperUK/dimplex-controller-hass/issues/219)) ([fe457af](https://github.com/KRoperUK/dimplex-controller-hass/commit/fe457afb3a44936dc6c5da79ab33320863af0223))
* honour the capability flags the controls were still ignoring ([#220](https://github.com/KRoperUK/dimplex-controller-hass/issues/220)) ([61f857e](https://github.com/KRoperUK/dimplex-controller-hass/commit/61f857e6adb83b6bea4daf7b899ea1616d879157))
* surface the engaged appliance modes and add advance control ([#170](https://github.com/KRoperUK/dimplex-controller-hass/issues/170)) ([873fc32](https://github.com/KRoperUK/dimplex-controller-hass/commit/873fc32067046ae1bdf5d02c7d04c4eb085c2e22))


### Bug Fixes

* **ci:** cut RC pre-releases on main again, and match sungrow's cleanup ([#171](https://github.com/KRoperUK/dimplex-controller-hass/issues/171)) ([a337512](https://github.com/KRoperUK/dimplex-controller-hass/commit/a3375123cd71cc775c591f0b88912dd9a33095c0))
* **ci:** match the release-please commit by subject, not anywhere in the body ([#172](https://github.com/KRoperUK/dimplex-controller-hass/issues/172)) ([194aee2](https://github.com/KRoperUK/dimplex-controller-hass/commit/194aee2979cc4b3b4cfa4e15e4c21b3bd3802cfe))
* **climate:** cap Away at the 18 °C the cloud actually accepts ([#177](https://github.com/KRoperUK/dimplex-controller-hass/issues/177)) ([158a95c](https://github.com/KRoperUK/dimplex-controller-hass/commit/158a95c073d06a0552a2e04cfda2a1c3a5dc6806)), closes [#174](https://github.com/KRoperUK/dimplex-controller-hass/issues/174)
* **climate:** make a preset establish its state, not add to it ([#176](https://github.com/KRoperUK/dimplex-controller-hass/issues/176)) ([c3453d5](https://github.com/KRoperUK/dimplex-controller-hass/commit/c3453d5f7e5936e44d09dccf7228cf5f39e2e4b1)), closes [#173](https://github.com/KRoperUK/dimplex-controller-hass/issues/173)
* **climate:** only a refusal may trigger the destructive schedule rewrite ([#204](https://github.com/KRoperUK/dimplex-controller-hass/issues/204)) ([d26bfef](https://github.com/KRoperUK/dimplex-controller-hass/commit/d26bfef912af234ebd1e2f2ab1b48f3b73abd711))
* **climate:** show writes immediately instead of waiting for a stale poll ([#210](https://github.com/KRoperUK/dimplex-controller-hass/issues/210)) ([4349ff6](https://github.com/KRoperUK/dimplex-controller-hass/commit/4349ff698b9258da1319ef7fec1d0cb61798950e))
* declare the Home Assistant floor the integration actually needs ([#195](https://github.com/KRoperUK/dimplex-controller-hass/issues/195)) ([2675e6c](https://github.com/KRoperUK/dimplex-controller-hass/commit/2675e6c62f59cdfc3c9795a041f0358037019af9))
* **docs:** prune the glossary to abbreviations that earn their tooltip ([#188](https://github.com/KRoperUK/dimplex-controller-hass/issues/188)) ([a086f2d](https://github.com/KRoperUK/dimplex-controller-hass/commit/a086f2d122005aab97e6805336cd3285e0f76b19))
* **docs:** restore the unofficial-project callout on the repo home page ([#194](https://github.com/KRoperUK/dimplex-controller-hass/issues/194)) ([0b1caf8](https://github.com/KRoperUK/dimplex-controller-hass/commit/0b1caf81739f6098ae81feb3eee5f8f845779c4b))
* **docs:** stop the home page grid cards falling apart ([#187](https://github.com/KRoperUK/dimplex-controller-hass/issues/187)) ([d50e984](https://github.com/KRoperUK/dimplex-controller-hass/commit/d50e984a21f793617e396605bf406120ae3e3970))
* filter the 255 °C sentinel from the thermostat and drop deprecated via_device ([#205](https://github.com/KRoperUK/dimplex-controller-hass/issues/205)) ([37e942c](https://github.com/KRoperUK/dimplex-controller-hass/commit/37e942c8f3b0c46d379057b68684ee1b94b7151b))
* keep runtime on the config entry, and let stale devices be removed ([#211](https://github.com/KRoperUK/dimplex-controller-hass/issues/211)) ([b5caad1](https://github.com/KRoperUK/dimplex-controller-hass/commit/b5caad1d843e5b029cd9a948caf77443ec1e9189))
* Quantum setpoint sentinel, clearer control errors, HA 2026.9 compat + pre-commit CI parity ([#165](https://github.com/KRoperUK/dimplex-controller-hass/issues/165)) ([f4d4f91](https://github.com/KRoperUK/dimplex-controller-hass/commit/f4d4f9184da8ab118142b5f1fbee49db445f6ee1))
* **sensor:** stop the 30-day energy window corrupting long-term statistics ([#203](https://github.com/KRoperUK/dimplex-controller-hass/issues/203)) ([cb6c6b2](https://github.com/KRoperUK/dimplex-controller-hass/commit/cb6c6b2a6ef984f31c2c033c6287949f3984fdfc))
* **services:** describe the Away range the cloud actually accepts ([#179](https://github.com/KRoperUK/dimplex-controller-hass/issues/179)) ([3e4eae0](https://github.com/KRoperUK/dimplex-controller-hass/commit/3e4eae094810a4b2e379776d7d2357dc2a11a964)), closes [#175](https://github.com/KRoperUK/dimplex-controller-hass/issues/175)
* set repository topics through the endpoint that accepts them ([#226](https://github.com/KRoperUK/dimplex-controller-hass/issues/226)) ([d102e5e](https://github.com/KRoperUK/dimplex-controller-hass/commit/d102e5eecf27b690be9174ddce627847857a6703))
* translate control failures everywhere, and make the energy memo work ([#206](https://github.com/KRoperUK/dimplex-controller-hass/issues/206)) ([2ef408d](https://github.com/KRoperUK/dimplex-controller-hass/commit/2ef408d81387dd066de06e88e9bd79f6973837d3))
* verify the account on reauth, key every entry, and log flow errors ([#209](https://github.com/KRoperUK/dimplex-controller-hass/issues/209)) ([cfb6179](https://github.com/KRoperUK/dimplex-controller-hass/commit/cfb6179088eaa16a13f8a3d749369dc1cf328f1a))

## [4.0.2](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.0.1...v4.0.2) (2026-07-18)


### Bug Fixes

* **ci:** stop prettier vs release-please thrash on manifest.json ([#157](https://github.com/KRoperUK/dimplex-controller-hass/issues/157)) ([35ef389](https://github.com/KRoperUK/dimplex-controller-hass/commit/35ef389d8bde07824876b60e9db7bc98d7502d83))
* **climate:** map frost protection / off timer modes to HVAC off ([#158](https://github.com/KRoperUK/dimplex-controller-hass/issues/158)) ([ca9626a](https://github.com/KRoperUK/dimplex-controller-hass/commit/ca9626a8c53471a0e35b154af9f86a2a7f087c78))
* **release:** resync release-please to v4.0.1 and attach HACS zip reliably ([#154](https://github.com/KRoperUK/dimplex-controller-hass/issues/154)) ([83ebfbe](https://github.com/KRoperUK/dimplex-controller-hass/commit/83ebfbeee9ea13045d5fc094b2a499296716f817))

## [4.0.1](https://github.com/KRoperUK/dimplex-controller-hass/compare/v4.0.0...v4.0.1) (2026-07-17)

### Miscellaneous

* Re-publish **4.0.0** as **4.0.1** with the HACS `dimplex.zip` release asset attached (GitHub immutable releases blocked adding assets to `v4.0.0` after publish). Same code as 4.0.0.

## [4.0.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v3.0.1...v4.0.0) (2026-07-14)


### ⚠ BREAKING CHANGES

* open-window switch, provisioning diagnostics, and entity docs ([#81](https://github.com/KRoperUK/dimplex-controller-hass/issues/81))
* add username/password credential auth to config flow ([#37](https://github.com/KRoperUK/dimplex-controller-hass/issues/37))

### Features

* accurate energy reporting with T1 telemetry + fix reload loop ([#61](https://github.com/KRoperUK/dimplex-controller-hass/issues/61)) ([993dbbe](https://github.com/KRoperUK/dimplex-controller-hass/commit/993dbbed9b56bfba6f0b67f6d957af85ee18edb6))
* add energy monitoring sensor ([#48](https://github.com/KRoperUK/dimplex-controller-hass/issues/48)) ([f580374](https://github.com/KRoperUK/dimplex-controller-hass/commit/f580374396382cd55aa30f46d097ebe5b181a5a5))
* add state-aware icons for EcoStart and Comfort entities ([#23](https://github.com/KRoperUK/dimplex-controller-hass/issues/23)) ([01ae73b](https://github.com/KRoperUK/dimplex-controller-hass/commit/01ae73b9efa8b769bff044a564fc9f17a6115bc0)), closes [#7](https://github.com/KRoperUK/dimplex-controller-hass/issues/7)
* add username/password credential auth to config flow ([#37](https://github.com/KRoperUK/dimplex-controller-hass/issues/37)) ([e4bef7e](https://github.com/KRoperUK/dimplex-controller-hass/commit/e4bef7eddce4c3204101df26e08a8af122a78fab))
* **assets:** add brand assets ([#53](https://github.com/KRoperUK/dimplex-controller-hass/issues/53)) ([203f7d8](https://github.com/KRoperUK/dimplex-controller-hass/commit/203f7d8ce9c270f3011f09d92e4b3a39e792955d))
* capability-aware climate + boost duration ([#108](https://github.com/KRoperUK/dimplex-controller-hass/issues/108)) ([a9d035b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a9d035bc865a71cf6aa6adabc9d2de6f8b4b640e))
* **ci:** add linting and testing workflows ([#1](https://github.com/KRoperUK/dimplex-controller-hass/issues/1)) ([f580610](https://github.com/KRoperUK/dimplex-controller-hass/commit/f5806109c20d53f2c73ebd3fd4c053c20d3ecbeb))
* **ci:** semver pre-release versions for HACS dev builds ([#84](https://github.com/KRoperUK/dimplex-controller-hass/issues/84)) ([5768e32](https://github.com/KRoperUK/dimplex-controller-hass/commit/5768e320dc013fc4d7667a95b70e5d99f45570b2))
* climate entity, daily/lifetime energy, split coordinators ([#78](https://github.com/KRoperUK/dimplex-controller-hass/issues/78)) ([25a054b](https://github.com/KRoperUK/dimplex-controller-hass/commit/25a054b7f2c94e92c89d9a252bbc446070881ff1))
* config entry diagnostics download (redacted) ([#103](https://github.com/KRoperUK/dimplex-controller-hass/issues/103)) ([4842360](https://github.com/KRoperUK/dimplex-controller-hass/commit/48423600f35a7dc49a97b85191c73050f7c95e27)), closes [#91](https://github.com/KRoperUK/dimplex-controller-hass/issues/91)
* domain services and repairs ([#107](https://github.com/KRoperUK/dimplex-controller-hass/issues/107)) ([309b83e](https://github.com/KRoperUK/dimplex-controller-hass/commit/309b83ec4276bc076a459a19dca68ca156f8981f))
* enrich device registry with serial and firmware metadata ([#65](https://github.com/KRoperUK/dimplex-controller-hass/issues/65)) ([a8aa20b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a8aa20bbf05550eb4a96a86142d76ff07cbdbb09))
* estimated power diagnostic and adaptive energy polling ([#106](https://github.com/KRoperUK/dimplex-controller-hass/issues/106)) ([5d095ef](https://github.com/KRoperUK/dimplex-controller-hass/commit/5d095ef6c959757472e3444f6e68b14d3168b1dd)), closes [#95](https://github.com/KRoperUK/dimplex-controller-hass/issues/95) [#96](https://github.com/KRoperUK/dimplex-controller-hass/issues/96)
* initial ([1a218f7](https://github.com/KRoperUK/dimplex-controller-hass/commit/1a218f709a85f660800e9e77a87b2a6ac6b1e8da))
* move hardcoded entity icons into icons.json ([#139](https://github.com/KRoperUK/dimplex-controller-hass/issues/139)) ([eea51b0](https://github.com/KRoperUK/dimplex-controller-hass/commit/eea51b0777ba7a1a79e815b23f813c66060d1e76)), closes [#131](https://github.com/KRoperUK/dimplex-controller-hass/issues/131)
* open-window switch, provisioning diagnostics, and entity docs ([#81](https://github.com/KRoperUK/dimplex-controller-hass/issues/81)) ([e4ac815](https://github.com/KRoperUK/dimplex-controller-hass/commit/e4ac815e4209fd1d38cd6657ba1500bf6e61fd28))
* prevent adding the same Dimplex account twice ([#124](https://github.com/KRoperUK/dimplex-controller-hass/issues/124)) ([3a99d70](https://github.com/KRoperUK/dimplex-controller-hass/commit/3a99d702fbcd6e80083f55f0364a9b5aca9e4f49))
* schedule read, zone devices, blueprints, multi-config docs ([#109](https://github.com/KRoperUK/dimplex-controller-hass/issues/109)) ([0a5375a](https://github.com/KRoperUK/dimplex-controller-hass/commit/0a5375a0f9b634d3d1b9cef66ba1a00dc29a3654))


### Bug Fixes

* add MOCK_ENTRY_DATA import for reauth tests ([#35](https://github.com/KRoperUK/dimplex-controller-hass/issues/35)) ([8db6f3d](https://github.com/KRoperUK/dimplex-controller-hass/commit/8db6f3d7a551551d551d95b3b0dcd1eb0a2c2c3d))
* bump dimplex-controller to &gt;=0.6.1; update energy telemetry docs ([#64](https://github.com/KRoperUK/dimplex-controller-hass/issues/64)) ([cab3dbd](https://github.com/KRoperUK/dimplex-controller-hass/commit/cab3dbd5ac732d71def0337092a933629aca8113))
* **ci:** roll over main RC tags when an RC number is already burned ([#80](https://github.com/KRoperUK/dimplex-controller-hass/issues/80)) ([37b83fc](https://github.com/KRoperUK/dimplex-controller-hass/commit/37b83fc550aa2504c813a3ffb13e6de5fbfd18ae))
* **ci:** stop force-pushing unsigned RC commits to dev ([#87](https://github.com/KRoperUK/dimplex-controller-hass/issues/87)) ([fa6f631](https://github.com/KRoperUK/dimplex-controller-hass/commit/fa6f63196d8adff782630f6fe8b97f864ff48ef8))
* **ci:** treat scripts changes as component-impacting ([#90](https://github.com/KRoperUK/dimplex-controller-hass/issues/90)) ([9fb07be](https://github.com/KRoperUK/dimplex-controller-hass/commit/9fb07be5e493d2153261fab17216c3f382aa16d5))
* **ci:** write HACS zip to absolute path ([#89](https://github.com/KRoperUK/dimplex-controller-hass/issues/89)) ([37bb091](https://github.com/KRoperUK/dimplex-controller-hass/commit/37bb0910269dd6fb942dd6cacffe19140e9e5331))
* declare _summary_cached/_summary_ts types to satisfy mypy ([#140](https://github.com/KRoperUK/dimplex-controller-hass/issues/140)) ([ac80b3d](https://github.com/KRoperUK/dimplex-controller-hass/commit/ac80b3d069e651bb9add1cfaec813f342fe59786))
* degrade energy report API errors gracefully instead of CannotConnect ([#59](https://github.com/KRoperUK/dimplex-controller-hass/issues/59)) ([c0696de](https://github.com/KRoperUK/dimplex-controller-hass/commit/c0696debc8d74291f8830e3b4e7ada336bde9c43))
* fallback to individual appliance overview queries on bulk failure ([#55](https://github.com/KRoperUK/dimplex-controller-hass/issues/55)) ([dfdbe4e](https://github.com/KRoperUK/dimplex-controller-hass/commit/dfdbe4e3b62eafd723dfd3d17a330a132f2b904e))
* **hacs:** ship dimplex.zip release assets for reliable installs ([#88](https://github.com/KRoperUK/dimplex-controller-hass/issues/88)) ([a2e9f6b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a2e9f6bda3023d79a9c3f9f0c5be5573f3d9c7bb))
* implement reauth config flow to allow token refresh on expiry ([#32](https://github.com/KRoperUK/dimplex-controller-hass/issues/32)) ([c71b002](https://github.com/KRoperUK/dimplex-controller-hass/commit/c71b0025d1279eeb27af8a2a37ea34870d41ba5f)), closes [#29](https://github.com/KRoperUK/dimplex-controller-hass/issues/29)
* keep T1 and T2 energy separate (no combined total) ([#110](https://github.com/KRoperUK/dimplex-controller-hass/issues/110)) ([9e42394](https://github.com/KRoperUK/dimplex-controller-hass/commit/9e423942ad356407193b3577c60bf028cd8a383e))
* parenthesise except in climate._boost_minutes and pin ruff ([#112](https://github.com/KRoperUK/dimplex-controller-hass/issues/112)) ([56285ce](https://github.com/KRoperUK/dimplex-controller-hass/commit/56285ce2a938c0e634186b13ce4154dad56d13de))
* parenthesize multi-type except for Python 3 ([#79](https://github.com/KRoperUK/dimplex-controller-hass/issues/79)) ([170e213](https://github.com/KRoperUK/dimplex-controller-hass/commit/170e213a2f2c1f2f86de31be0087991f7403f060))
* prettier ignore changelog ([#3](https://github.com/KRoperUK/dimplex-controller-hass/issues/3)) ([b286bef](https://github.com/KRoperUK/dimplex-controller-hass/commit/b286bef41789baa5234655d5932ea03677f99192))
* refresh status after control services so state updates promptly ([#125](https://github.com/KRoperUK/dimplex-controller-hass/issues/125)) ([5db4e8c](https://github.com/KRoperUK/dimplex-controller-hass/commit/5db4e8c17370c6accc9ffc73cdc29fd0dbd13d6e))
* **release:** attach dimplex.zip to stable releases and bump to 3.0.1 ([#142](https://github.com/KRoperUK/dimplex-controller-hass/issues/142)) ([6cd4527](https://github.com/KRoperUK/dimplex-controller-hass/commit/6cd4527000a44092ed3c73d0a4d7dc4e00620512))
* replace module-global _SKIP_RELOAD_ENTRY_IDS with options-diff ([#138](https://github.com/KRoperUK/dimplex-controller-hass/issues/138)) ([389d3cc](https://github.com/KRoperUK/dimplex-controller-hass/commit/389d3ccea3322d310cc6abe876f061753958763b)), closes [#130](https://github.com/KRoperUK/dimplex-controller-hass/issues/130)
* require dimplex-controller&gt;=0.3.0 for headless login support ([#39](https://github.com/KRoperUK/dimplex-controller-hass/issues/39)) ([6f33a0d](https://github.com/KRoperUK/dimplex-controller-hass/commit/6f33a0d98bebd1a4c9c2e4af0ad26928322aedec))
* require dimplex-controller&gt;=0.8.0 and document 3.0.0 upgrade ([#82](https://github.com/KRoperUK/dimplex-controller-hass/issues/82)) ([ded06c5](https://github.com/KRoperUK/dimplex-controller-hass/commit/ded06c51f938f55e11e2f21f2667672aafc79c15))
* resolve all six open dimplex-controller-hass issues ([#120](https://github.com/KRoperUK/dimplex-controller-hass/issues/120)) ([8e47cff](https://github.com/KRoperUK/dimplex-controller-hass/commit/8e47cff7af6fdcb5b6942524511ee79603eb2f65))
* restore async_setup_entry function signature ([#34](https://github.com/KRoperUK/dimplex-controller-hass/issues/34)) ([280061e](https://github.com/KRoperUK/dimplex-controller-hass/commit/280061e32870ea4c41f65c7465675cf6fa0773cc))
* revert entity IDs to match CI test environment ([#36](https://github.com/KRoperUK/dimplex-controller-hass/issues/36)) ([e0be792](https://github.com/KRoperUK/dimplex-controller-hass/commit/e0be792750c1fda6d0266272b6f29299ff7022ff))
* use TOTAL_INCREASING for lifetime energy sensors ([#134](https://github.com/KRoperUK/dimplex-controller-hass/issues/134)) ([d2f3fc7](https://github.com/KRoperUK/dimplex-controller-hass/commit/d2f3fc751bb674702b001ad7b04c14a8df068272)), closes [#127](https://github.com/KRoperUK/dimplex-controller-hass/issues/127)


### Performance Improvements

* cache energy summary per coordinator update cycle ([#136](https://github.com/KRoperUK/dimplex-controller-hass/issues/136)) ([a9c554e](https://github.com/KRoperUK/dimplex-controller-hass/commit/a9c554e223215a41a99e2fdf1244386be9ea8fd1)), closes [#128](https://github.com/KRoperUK/dimplex-controller-hass/issues/128)
* fetch timer schedules on a slow cadence instead of every status poll ([#123](https://github.com/KRoperUK/dimplex-controller-hass/issues/123)) ([b543c37](https://github.com/KRoperUK/dimplex-controller-hass/commit/b543c378747e8c8ac15648b768723ac74c58cccd))

## [3.0.1](https://github.com/KRoperUK/dimplex-controller-hass/compare/v3.0.0...v3.0.1) (2026-07-14)


### Bug Fixes

* **release:** attach dimplex.zip asset to stable releases ([#141](https://github.com/KRoperUK/dimplex-controller-hass/issues/141))
* **release:** build zip inline in release-please workflow to avoid GITHUB_TOKEN event limitation

## [3.0.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v2.0.0...v3.0.0) (2026-07-13)


### ⚠ BREAKING CHANGES

* open-window switch, provisioning diagnostics, and entity docs ([#81](https://github.com/KRoperUK/dimplex-controller-hass/issues/81))

### Features

* accurate energy reporting with T1 telemetry + fix reload loop ([#61](https://github.com/KRoperUK/dimplex-controller-hass/issues/61)) ([993dbbe](https://github.com/KRoperUK/dimplex-controller-hass/commit/993dbbed9b56bfba6f0b67f6d957af85ee18edb6))
* add energy monitoring sensor ([#48](https://github.com/KRoperUK/dimplex-controller-hass/issues/48)) ([f580374](https://github.com/KRoperUK/dimplex-controller-hass/commit/f580374396382cd55aa30f46d097ebe5b181a5a5))
* **assets:** add brand assets ([#53](https://github.com/KRoperUK/dimplex-controller-hass/issues/53)) ([203f7d8](https://github.com/KRoperUK/dimplex-controller-hass/commit/203f7d8ce9c270f3011f09d92e4b3a39e792955d))
* capability-aware climate + boost duration ([#108](https://github.com/KRoperUK/dimplex-controller-hass/issues/108)) ([a9d035b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a9d035bc865a71cf6aa6adabc9d2de6f8b4b640e))
* **ci:** semver pre-release versions for HACS dev builds ([#84](https://github.com/KRoperUK/dimplex-controller-hass/issues/84)) ([5768e32](https://github.com/KRoperUK/dimplex-controller-hass/commit/5768e320dc013fc4d7667a95b70e5d99f45570b2))
* climate entity, daily/lifetime energy, split coordinators ([#78](https://github.com/KRoperUK/dimplex-controller-hass/issues/78)) ([25a054b](https://github.com/KRoperUK/dimplex-controller-hass/commit/25a054b7f2c94e92c89d9a252bbc446070881ff1))
* config entry diagnostics download (redacted) ([#103](https://github.com/KRoperUK/dimplex-controller-hass/issues/103)) ([4842360](https://github.com/KRoperUK/dimplex-controller-hass/commit/48423600f35a7dc49a97b85191c73050f7c95e27)), closes [#91](https://github.com/KRoperUK/dimplex-controller-hass/issues/91)
* domain services and repairs ([#107](https://github.com/KRoperUK/dimplex-controller-hass/issues/107)) ([309b83e](https://github.com/KRoperUK/dimplex-controller-hass/commit/309b83ec4276bc076a459a19dca68ca156f8981f))
* enrich device registry with serial and firmware metadata ([#65](https://github.com/KRoperUK/dimplex-controller-hass/issues/65)) ([a8aa20b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a8aa20bbf05550eb4a96a86142d76ff07cbdbb09))
* estimated power diagnostic and adaptive energy polling ([#106](https://github.com/KRoperUK/dimplex-controller-hass/issues/106)) ([5d095ef](https://github.com/KRoperUK/dimplex-controller-hass/commit/5d095ef6c959757472e3444f6e68b14d3168b1dd)), closes [#95](https://github.com/KRoperUK/dimplex-controller-hass/issues/95) [#96](https://github.com/KRoperUK/dimplex-controller-hass/issues/96)
* move hardcoded entity icons into icons.json ([#139](https://github.com/KRoperUK/dimplex-controller-hass/issues/139)) ([eea51b0](https://github.com/KRoperUK/dimplex-controller-hass/commit/eea51b0777ba7a1a79e815b23f813c66060d1e76)), closes [#131](https://github.com/KRoperUK/dimplex-controller-hass/issues/131)
* open-window switch, provisioning diagnostics, and entity docs ([#81](https://github.com/KRoperUK/dimplex-controller-hass/issues/81)) ([e4ac815](https://github.com/KRoperUK/dimplex-controller-hass/commit/e4ac815e4209fd1d38cd6657ba1500bf6e61fd28))
* prevent adding the same Dimplex account twice ([#124](https://github.com/KRoperUK/dimplex-controller-hass/issues/124)) ([3a99d70](https://github.com/KRoperUK/dimplex-controller-hass/commit/3a99d702fbcd6e80083f55f0364a9b5aca9e4f49))
* schedule read, zone devices, blueprints, multi-config docs ([#109](https://github.com/KRoperUK/dimplex-controller-hass/issues/109)) ([0a5375a](https://github.com/KRoperUK/dimplex-controller-hass/commit/0a5375a0f9b634d3d1b9cef66ba1a00dc29a3654))


### Bug Fixes

* bump dimplex-controller to &gt;=0.6.1; update energy telemetry docs ([#64](https://github.com/KRoperUK/dimplex-controller-hass/issues/64)) ([cab3dbd](https://github.com/KRoperUK/dimplex-controller-hass/commit/cab3dbd5ac732d71def0337092a933629aca8113))
* **ci:** roll over main RC tags when an RC number is already burned ([#80](https://github.com/KRoperUK/dimplex-controller-hass/issues/80)) ([37b83fc](https://github.com/KRoperUK/dimplex-controller-hass/commit/37b83fc550aa2504c813a3ffb13e6de5fbfd18ae))
* **ci:** stop force-pushing unsigned RC commits to dev ([#87](https://github.com/KRoperUK/dimplex-controller-hass/issues/87)) ([fa6f631](https://github.com/KRoperUK/dimplex-controller-hass/commit/fa6f63196d8adff782630f6fe8b97f864ff48ef8))
* **ci:** treat scripts changes as component-impacting ([#90](https://github.com/KRoperUK/dimplex-controller-hass/issues/90)) ([9fb07be](https://github.com/KRoperUK/dimplex-controller-hass/commit/9fb07be5e493d2153261fab17216c3f382aa16d5))
* **ci:** write HACS zip to absolute path ([#89](https://github.com/KRoperUK/dimplex-controller-hass/issues/89)) ([37bb091](https://github.com/KRoperUK/dimplex-controller-hass/commit/37bb0910269dd6fb942dd6cacffe19140e9e5331))
* declare _summary_cached/_summary_ts types to satisfy mypy ([#140](https://github.com/KRoperUK/dimplex-controller-hass/issues/140)) ([ac80b3d](https://github.com/KRoperUK/dimplex-controller-hass/commit/ac80b3d069e651bb9add1cfaec813f342fe59786))
* degrade energy report API errors gracefully instead of CannotConnect ([#59](https://github.com/KRoperUK/dimplex-controller-hass/issues/59)) ([c0696de](https://github.com/KRoperUK/dimplex-controller-hass/commit/c0696debc8d74291f8830e3b4e7ada336bde9c43))
* fallback to individual appliance overview queries on bulk failure ([#55](https://github.com/KRoperUK/dimplex-controller-hass/issues/55)) ([dfdbe4e](https://github.com/KRoperUK/dimplex-controller-hass/commit/dfdbe4e3b62eafd723dfd3d17a330a132f2b904e))
* **hacs:** ship dimplex.zip release assets for reliable installs ([#88](https://github.com/KRoperUK/dimplex-controller-hass/issues/88)) ([a2e9f6b](https://github.com/KRoperUK/dimplex-controller-hass/commit/a2e9f6bda3023d79a9c3f9f0c5be5573f3d9c7bb))
* keep T1 and T2 energy separate (no combined total) ([#110](https://github.com/KRoperUK/dimplex-controller-hass/issues/110)) ([9e42394](https://github.com/KRoperUK/dimplex-controller-hass/commit/9e423942ad356407193b3577c60bf028cd8a383e))
* parenthesise except in climate._boost_minutes and pin ruff ([#112](https://github.com/KRoperUK/dimplex-controller-hass/issues/112)) ([56285ce](https://github.com/KRoperUK/dimplex-controller-hass/commit/56285ce2a938c0e634186b13ce4154dad56d13de))
* parenthesize multi-type except for Python 3 ([#79](https://github.com/KRoperUK/dimplex-controller-hass/issues/79)) ([170e213](https://github.com/KRoperUK/dimplex-controller-hass/commit/170e213a2f2c1f2f86de31be0087991f7403f060))
* refresh status after control services so state updates promptly ([#125](https://github.com/KRoperUK/dimplex-controller-hass/issues/125)) ([5db4e8c](https://github.com/KRoperUK/dimplex-controller-hass/commit/5db4e8c17370c6accc9ffc73cdc29fd0dbd13d6e))
* replace module-global _SKIP_RELOAD_ENTRY_IDS with options-diff ([#138](https://github.com/KRoperUK/dimplex-controller-hass/issues/138)) ([389d3cc](https://github.com/KRoperUK/dimplex-controller-hass/commit/389d3ccea3322d310cc6abe876f061753958763b)), closes [#130](https://github.com/KRoperUK/dimplex-controller-hass/issues/130)
* require dimplex-controller&gt;=0.8.0 and document 3.0.0 upgrade ([#82](https://github.com/KRoperUK/dimplex-controller-hass/issues/82)) ([ded06c5](https://github.com/KRoperUK/dimplex-controller-hass/commit/ded06c51f938f55e11e2f21f2667672aafc79c15))
* resolve all six open dimplex-controller-hass issues ([#120](https://github.com/KRoperUK/dimplex-controller-hass/issues/120)) ([8e47cff](https://github.com/KRoperUK/dimplex-controller-hass/commit/8e47cff7af6fdcb5b6942524511ee79603eb2f65))
* use TOTAL_INCREASING for lifetime energy sensors ([#134](https://github.com/KRoperUK/dimplex-controller-hass/issues/134)) ([d2f3fc7](https://github.com/KRoperUK/dimplex-controller-hass/commit/d2f3fc751bb674702b001ad7b04c14a8df068272)), closes [#127](https://github.com/KRoperUK/dimplex-controller-hass/issues/127)


### Performance Improvements

* cache energy summary per coordinator update cycle ([#136](https://github.com/KRoperUK/dimplex-controller-hass/issues/136)) ([a9c554e](https://github.com/KRoperUK/dimplex-controller-hass/commit/a9c554e223215a41a99e2fdf1244386be9ea8fd1)), closes [#128](https://github.com/KRoperUK/dimplex-controller-hass/issues/128)
* fetch timer schedules on a slow cadence instead of every status poll ([#123](https://github.com/KRoperUK/dimplex-controller-hass/issues/123)) ([b543c37](https://github.com/KRoperUK/dimplex-controller-hass/commit/b543c378747e8c8ac15648b768723ac74c58cccd))

## [2.0.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v1.1.1...v2.0.0) (2026-06-22)


### ⚠ BREAKING CHANGES

* add username/password credential auth to config flow ([#37](https://github.com/KRoperUK/dimplex-controller-hass/issues/37))

### Features

* add username/password credential auth to config flow ([#37](https://github.com/KRoperUK/dimplex-controller-hass/issues/37)) ([e4bef7e](https://github.com/KRoperUK/dimplex-controller-hass/commit/e4bef7eddce4c3204101df26e08a8af122a78fab))


### Bug Fixes

* require dimplex-controller&gt;=0.3.0 for headless login support ([#39](https://github.com/KRoperUK/dimplex-controller-hass/issues/39)) ([6f33a0d](https://github.com/KRoperUK/dimplex-controller-hass/commit/6f33a0d98bebd1a4c9c2e4af0ad26928322aedec))

## [1.1.1](https://github.com/KRoperUK/dimplex-controller-hass/compare/v1.1.0...v1.1.1) (2026-06-22)


### Bug Fixes

* add MOCK_ENTRY_DATA import for reauth tests ([#35](https://github.com/KRoperUK/dimplex-controller-hass/issues/35)) ([8db6f3d](https://github.com/KRoperUK/dimplex-controller-hass/commit/8db6f3d7a551551d551d95b3b0dcd1eb0a2c2c3d))
* implement reauth config flow to allow token refresh on expiry ([#32](https://github.com/KRoperUK/dimplex-controller-hass/issues/32)) ([c71b002](https://github.com/KRoperUK/dimplex-controller-hass/commit/c71b0025d1279eeb27af8a2a37ea34870d41ba5f)), closes [#29](https://github.com/KRoperUK/dimplex-controller-hass/issues/29)
* restore async_setup_entry function signature ([#34](https://github.com/KRoperUK/dimplex-controller-hass/issues/34)) ([280061e](https://github.com/KRoperUK/dimplex-controller-hass/commit/280061e32870ea4c41f65c7465675cf6fa0773cc))
* revert entity IDs to match CI test environment ([#36](https://github.com/KRoperUK/dimplex-controller-hass/issues/36)) ([e0be792](https://github.com/KRoperUK/dimplex-controller-hass/commit/e0be792750c1fda6d0266272b6f29299ff7022ff))

## [1.1.0](https://github.com/KRoperUK/dimplex-controller-hass/compare/v1.0.0...v1.1.0) (2026-06-10)


### Features

* add state-aware icons for EcoStart and Comfort entities ([#23](https://github.com/KRoperUK/dimplex-controller-hass/issues/23)) ([01ae73b](https://github.com/KRoperUK/dimplex-controller-hass/commit/01ae73b9efa8b769bff044a564fc9f17a6115bc0)), closes [#7](https://github.com/KRoperUK/dimplex-controller-hass/issues/7)


### Bug Fixes

* prettier ignore changelog ([#3](https://github.com/KRoperUK/dimplex-controller-hass/issues/3)) ([b286bef](https://github.com/KRoperUK/dimplex-controller-hass/commit/b286bef41789baa5234655d5932ea03677f99192))

## 1.0.0 (2026-02-17)


### Features

* **ci:** add linting and testing workflows ([#1](https://github.com/KRoperUK/dimplex-controller-hass/issues/1)) ([f580610](https://github.com/KRoperUK/dimplex-controller-hass/commit/f5806109c20d53f2c73ebd3fd4c053c20d3ecbeb))
* initial ([1a218f7](https://github.com/KRoperUK/dimplex-controller-hass/commit/1a218f709a85f660800e9e77a87b2a6ac6b1e8da))
