# Headless multiplayer checks on Windows

Close Unity and the MPPM clones. From the project root in PowerShell run the networking suite.

```powershell
.\Tools\Run-MultiplayerQA.ps1
```

For repeated ownership checks use `-Suite Handoff -Runs 3`. For all PlayMode tests use `-Suite PlayMode`. Each run starts one hidden editor with graphics disabled and two job workers, then waits for it to exit before starting the next run. Allow extra time after changing scripts or packages. The default timeout is 600 seconds per editor. To override editor discovery pass `-UnityPath` with the path to the version in `ProjectSettings/ProjectVersion.txt`.

Every invocation writes NUnit XML, editor logs and a JSON summary under `Logs/MultiplayerQA`. The script stops on the first failed run, skipped test or missing required scenario. If Unity exits before producing XML, inspect the editor log. Memory is the sampled editor process working set. Asset workers and other processes are additional. The script restores the scene list and PlayerSettings from pre-run copies, and compares personal settings, progression and save-key hashes. Avoid editing those files during a run.

## What the handoff fixture exercises

Three NGO managers communicate over loopback in one process. A local distributed-authority host stays alive as the state service. The test promotes a client, then transfers ownership to the other client either before or after the first disconnects. It checks the surviving replicas and their ability to publish further state. In the editor it also loads the HOPball prefab, equips it with an inactive carrier, then verifies the holder, original scoring deadline and energy drain. This covers the ball's energy clock. A full match with team scoring and the pickup interaction remains a separate test. Search for `[HOP QA]` in the log for each completed phase.

The tests use HOP's match state and ammo logic directly. They bypass the global player registry because all three peers share one process. Team, tagged status, hill points and reload transitions are set as fixtures. No movement, rendering, live lobby, authentication or cloud election is exercised. A pass covers synchronized snapshots. It does not establish that an action still in flight at disconnection was preserved. Keep a short live MPPM check for those boundaries. NGO's internal promotion method and runtime prefab hash are accessed only in tests. Check both bindings when upgrading NGO.
