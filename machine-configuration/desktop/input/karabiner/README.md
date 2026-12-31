Karabiner-Elements is installed through Homebrew. The Nix-owned activation checks the installed application's full version before changing the system and upgrades only the Karabiner cask when it falls below the declared minimum. Once the minimum is satisfied, activation performs no Homebrew upgrade or network request for this check. Installation failure or a version that remains too old aborts activation.

The minimum includes the upstream fix for [shared-secret desynchronization][shared-secret-fix], which could freeze application detection while ordinary IPC probes continued to succeed. This failure disabled browser-specific remaps without removing their configuration. Homebrew's normal `--no-upgrade` activation alone does not keep an already-installed cask above that minimum.

Rules are generated from Nix and copied to `~/.config/karabiner/karabiner.json`; [Karabiner does not reliably observe changes through a symlink][config-file-path]. A changed configuration restarts the core-service agent and console-user-server app. Application-focus guards remain default-deny while Hammerspoon reasserts the active application after startup. Karabiner's vendor-managed services own keyboard capture; legacy nix-darwin service registrations are removed to avoid competing installations.

Hammerspoon compares the front application every 5 seconds without starting a program. It starts `karabiner_cli` only when the answer changed or the core service log moved, which is how it notices that Karabiner restarted and lost the variables.

Karabiner 16.3.0 starts its two service helpers every 3 seconds to check itself, and no setting turns that off. Version 17.0.0 stops once the checks pass, but moves `karabiner_cli`, renames the launchd services this folder restarts, needs its daemon approved by hand in System Settings, and has open reports of [remapping stopping][remapping-stops] until the daemon is killed.

The existing restart-on-wake daemon remains the recovery fallback for failed IPC probes and missing processes. Karabiner's own Quit and uninstall paths unregister the vendor agents, which persists across reboots and leaves launchd nothing to restart, so a probe that finds the console-user-server missing and the agents unregistered re-registers them through the vendor registrar. Its periodic safety check leaves healthy services running. `karabiner-status` reports the current probe snapshot. This recovery mechanism cannot prove that application-specific remapping works; verify those shortcuts in the target application.

The workspace switcher's Cmd+Tab rule uses [`to.send_user_command`][send-user-command] to reach its existing UNIX datagram socket without launching a shell on each keypress. The dictation rule holds F19 for as long as Space is down, and Hammerspoon answers F19 by telling Hex to start and stop; Karabiner starts its shell commands at utility priority, which a busy Mac delays by seconds. Other rules use `shell_command` for application-launch and Hammerspoon operations.

[shared-secret-fix]: https://github.com/pqrs-org/Karabiner-Elements/issues/4470#issuecomment-4970021974
[config-file-path]: https://karabiner-elements.pqrs.org/docs/manual/misc/configuration-file-path/
[send-user-command]: https://karabiner-elements.pqrs.org/docs/json/complex-modifications-manipulator-definition/to/send-user-command/
[remapping-stops]: https://github.com/pqrs-org/Karabiner-Elements/issues/4649
