// Final cut: pieces of the 60 s master timeline, played back to back.
// Starts with a cold open (the blizzard) under the hook line, then the story with the
// silent gaps between narration lines trimmed down. Times are on the master timeline.
// A third value of true mutes the master narration for that piece (the cold open gets the hook line instead).
module.exports = {
  HOOK_AT: 0.1, // where the hook voice line starts in the final cut
  HOOK_KEEP: [[0.2, 3.0], [3.5, 5.36]], // pieces of hook_raw.mp3 to keep (shortens its pause)
  SEGMENTS: [
    [36.7, 39.3, true],   // cold open 1: blizzard, hose out of control  ("If your garden hose ever sprays snow...")
    [22.6, 24.6, true],   // cold open 2: Pip aims it at the sky        ("...never point it at the sky.")
    [0.0, 8.9],     // heat -> tap -> nozzle coughs snow
    [9.55, 18.7],   // reaction -> lawn turns white -> Pip -> snowman
    [20.37, 27.9],  // Pip aims at the sky -> cloud -> snowfall
    [30.37, 39.3],  // tap spins and pops -> blizzard
    [40.28, 47.45],  // mailbox + car vanish -> the dial with a sun
    [48.15, 48.8],  // quick glance between them
    [49.45, 60.0],   // click -> melt -> one more idea -> tiny cloud
  ],
};
