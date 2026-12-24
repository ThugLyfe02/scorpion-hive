# CHRONOS / PHOENIX: checkpoint and recovery rehearsal

This is a bounded recovery tool, not a live rollback daemon. Never run a second
gateway with the same Discord credential. Commands below use the existing
Scorpion profile and preserve its named volume. First verify the current
deployment; note the old commit SHA and image ID locally (no token output).
Fetch and select the reviewed candidate source while leaving the old container running; the new recovery CLI is in that source. Record the old image ID and retain a local image tag before building the candidate. Do not replace the running gateway until the checkpoint and rehearsal pass.

    docker compose -f compose.yaml -f compose.scorpion.yaml stop hive
    docker compose -f compose.yaml -f compose.scorpion.yaml run --rm --no-deps --build hive python -m hive.recovery checkpoint --label before-v6 --writers-stopped
    docker compose -f compose.yaml -f compose.scorpion.yaml run --rm --no-deps hive python -m hive.recovery verify /data/checkpoints/before-v6
    docker compose -f compose.yaml -f compose.scorpion.yaml run --rm --no-deps hive python -m hive.recovery rehearse /data/checkpoints/before-v6 /data/rehearsal-before-v6

Use unique labels and directories each time. The checkpoint uses SQLite backup,
integrity_check, foreign_key_check, SHA-256, file and directory fsync. A manifest
is an integrity record, not a signature. Rehearsal creates new files and revokes
historical Terminal pairing and session credentials in the isolated copy. The
original databases remain unchanged. Only the exact standard two filenames
are supported by this CLI. Quiescing the sole writer is a human precondition,
not automatically verified by the CLI.

The checkpoint and rehearsal contain private community records. Keep them local,
access-restricted, never commit them, and remove rehearsals after checking.
Export an encrypted copy to separate approved storage for host-loss recovery;
a second copy in the same Docker volume does not protect against disk loss.
Set a retention period and reconcile member erasures before restoring historical
records. No automatic restoration of erased data is authorized.

After verification, select the qualified exact commit, rebuild once and run
livecheck, then validate old member progress and the existing persistent panel.
On failure stop the candidate. Do not blindly start old code against a migrated
database; compare schema compatibility and rehearse any restoration offline.
Do not use docker compose down -v. Restart policy handles process exits, not
data corruption or host shutdown. Real Mac recovery rehearsal still required.

## V7 cooperative fencing
New gateways hold an exclusive kernel file lock on the data directory for their lifetime. Checkpoint CLI acquires the same lock before copying. The original pre-V7 runtime does not participate: stop it manually before the first upgrade. All writers must share the same filesystem; do not delete the lock file or use separate data volumes with the same bot token. This lock does not fence external tools or distributed storage.
