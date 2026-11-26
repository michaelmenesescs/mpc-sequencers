# The sequencer clock

Each engine owns a thread. That is not an optimisation — it is required by the host, and it was measured.

## What the host does

MPC OS loads a VST2 on a *plugin track* and calls the plugin's `process()` only while that track is being
processed. It also never sends the VST transport: a diagnostic build on an MPC Live II logged the host
tempo arriving once (`tempo_msgs=1`) and **no transport at all** (`transport_msgs=0`) across minutes of
playback, so an engine that gated its playback on `transport = "1"` never started.

Two symptoms followed from that, both reported from the device:

- nothing was delivered to the MIDI track routed to hardware (the engine was idle: `playing=0`, `notes=0`);
- the sequencer only ran while its own track was the active one.

Routing was never the problem: the plugin's ALSA port is picked up by MPC as soon as the plugin loads —
`/proc/asound/seq/clients` shows `Client 131 : "sting 1"` with `Connecting To: 130:14` (MPC 3).

## What the engine does now

```
create()  ->  pthread_create(clock_thread)          one per instance, 1 ms tick
              loop: dt = monotonic_now - last
                    frames = dt * 44100 + carry     (carry keeps the fraction; drift-free)
                    lock; advance(s, frames)        (<= 256 frames per call)
                    unlock
```

- `advance()` is the old `render()` body: it walks the note events that fall inside the elapsed window.
  It is called **only** from the clock thread, so `pos`, `next_step`/`next_pulse` and `off_at` have a
  single owner.
- `render()` now only writes silence; the plugin still has to produce an output buffer, but timing no
  longer depends on it being called.
- `set_param()` takes the same mutex, so the UI thread cannot change `bpm` mid-step.
- **Transport policy:** the wrapper still reports `transport` when a host provides it. If a transport
  message has ever arrived, the engine follows it (play/stop, and a locate restarts the pattern). If none
  has arrived, the engine **free-runs** at the host tempo (120 BPM until one is sent) — that is the case
  on MPC, and it is what makes the plugin behave like a DAW's background player.
- `destroy()` stops the thread, joins it, then sends the note-off and closes the ALSA client.

Measured after the change, on the device: `playing=1`, `pos` advancing, `notes` climbing continuously with
`transport_msgs=0`; and `notes` still climbing after switching to another track (175 -> 296 while a
different track was selected).

## Limits worth knowing

- The clock is a 1 ms `nanosleep` loop, not sample-accurate: a note lands within about 1 ms (0.04 of a
  1/16 note at 120 BPM). Good enough for MIDI; the audio-block path would have been sample-exact but is
  not called when the track is idle.
- If MPC ever *destroys* the plugin instance when you leave the track, the thread goes with it. Loading
  the plugin again is then required. (Observed so far: the instance and its ALSA client survive track
  switches.)
- A background daemon that owns the ALSA port, with the plugin as a remote control, is the next step if a
  host ever unloads plugins aggressively — the same pattern as the MPC Remote addin.
