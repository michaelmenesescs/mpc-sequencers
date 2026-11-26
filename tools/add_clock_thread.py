#!/usr/bin/env python3
"""Give an engine its own clock thread, exactly as sting now has.

  python3 tools/add_clock_thread.py ports/ml185/src/engine.c ml_t ml185
  python3 tools/add_clock_thread.py ports/snake/src/engine.c snake_t snake

Why: a VST2 plugin on an MPC track only runs while MPC processes that track, and MPC never sends transport
(measured on a Live II: transport_msgs=0 while tempo arrives once), so a sequencer that stepped from
render() was silent and stopped when another track was selected. The engine now owns a 1 ms thread:
it steps itself, free-runs when the host gives no transport, and follows transport when one arrives.
"""
import os
import re
import sys

path, typedef, tag = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(path).read()
if "clock_thread" in s:
    sys.exit("%s already has a clock thread" % path)

# 1. includes
if "#include <pthread.h>" not in s:
    s = s.replace("#include <string.h>", "#include <string.h>\n#include <pthread.h>\n#include <time.h>", 1)

# 2. state
s = s.replace("""    char port_name[32];
} %s;""" % typedef,
"""    char port_name[32];
    /* own clock (see docs/CLOCK.md): the sequencer steps itself on a 1 ms thread, so it keeps running while
     * MPC processes another track, and it does not depend on the host sending transport. */
    pthread_t clock;
    pthread_mutex_t lock;
    int running, transport_seen, host_bpm_seen, thread_started;
    double frame_carry;
} %s;""" % typedef, 1)

# 3. render() -> advance(): the stepping body gets its own function, render() only writes silence
m = re.search(r"static void render\(void \*p, int16_t \*out, int frames\) \{\n(.*?)\n\}\n", s, re.S)
if not m:
    sys.exit("render() not found in %s" % path)
body = m.group(1)
old = m.group(0)
new = """/* advance the sequencer by `frames` sample-frames. Called ONLY from the clock thread, so the sequencer
 * state (pos / next_* / off_at / cur_note) has a single owner. */
static void advance(%s *s, int frames) {
%s
}

static double now_s(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + (double)t.tv_nsec * 1e-9;
}

static void *clock_thread(void *arg) {
    %s *s = (%s *)arg;
    double last = now_s();
    while (1) {
        struct timespec ts = {0, 1000000L};
        nanosleep(&ts, NULL);
        double t = now_s(), dt = t - last;
        last = t;
        if (!s->running) break;
        if (dt <= 0 || dt > 0.25) continue;                 /* a stall: skip it rather than burst */
        double ff = dt * 44100.0 + s->frame_carry;
        int frames = (int)ff;
        s->frame_carry = ff - frames;
        if (frames <= 0) continue;
        pthread_mutex_lock(&s->lock);
        if (!s->transport_seen) s->playing = 1;             /* no transport from the host: free-run */
        for (int done = 0; done < frames; done += 256)
            advance(s, frames - done > 256 ? 256 : frames - done);
        pthread_mutex_unlock(&s->lock);
    }
    return NULL;
}

/* MPC calls this for every audio block while the track is processed; the audio is silent (a generator).
 * The timing does not live here any more - the clock thread owns it. */
static void render(void *p, int16_t *out, int frames) {
    (void)p;
    memset(out, 0, (size_t)frames * 4);
}
""" % (typedef, body.replace("    if (!s->playing) return;\n", "    if (!s->playing) return;\n"), typedef, typedef)
s = s.replace(old, new, 1)

# 4. create(): mutex + thread, just before the successful return
old_ret = "    return s;\n}"
idx = s.index("static void *create(")
ret = s.index(old_ret, idx)
s = s[:ret] + """    /* the sequencer's own clock: from here on it runs whether or not MPC processes this track */
    pthread_mutex_init(&s->lock, NULL);
    s->running = 1;
    s->thread_started = pthread_create(&s->clock, NULL, clock_thread, s) == 0;
    return s;
}""" + s[ret + len(old_ret):]

# 5. destroy(): stop and join before closing ALSA
s = s.replace("""static void destroy(void *p) {
    %s *s = p;
    if (!s) return;
    note_off(s);""" % typedef,
"""static void destroy(void *p) {
    %s *s = p;
    if (!s) return;
    s->running = 0;
    if (s->thread_started) pthread_join(s->clock, NULL);
    pthread_mutex_lock(&s->lock);
    note_off(s);
    pthread_mutex_unlock(&s->lock);
    pthread_mutex_destroy(&s->lock);""" % typedef, 1)

# 6. set_param(): the clock thread reads these fields, so serialise writes
s = s.replace("""static void set_param(void *p, const char *k, const char *v) {
    %s *s = p;""" % typedef,
"""static void set_param_unlocked(%s *s, const char *k, const char *v);

static void set_param(void *p, const char *k, const char *v) {
    %s *s = p;
    if (!s) return;
    pthread_mutex_lock(&s->lock);
    set_param_unlocked(s, k, v);
    pthread_mutex_unlock(&s->lock);
}

static void set_param_unlocked(%s *s, const char *k, const char *v) {""" % (typedef, typedef, typedef), 1)

# 7. remember whether the host actually talks to us
s = s.replace('else if (!strcmp(k, "transport")) {', 'else if (!strcmp(k, "transport")) {\n        s->transport_seen = 1;', 1)
s = s.replace("if (b > 1) s->bpm = b; }", "if (b > 1) { s->bpm = b; s->host_bpm_seen = 1; } }", 1)

open(path, "w").write(s)
print("%s: clock thread added (%d lines)" % (path, s.count("\n")))
for marker in ("clock_thread", "advance(", "pthread_create", "transport_seen = 1"):
    print("  ", marker, "->", s.count(marker))
