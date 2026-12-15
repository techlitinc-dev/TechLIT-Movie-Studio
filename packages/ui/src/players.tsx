"use client";

import { useState } from "react";
import { Button } from "./button";

export function VideoPlayer({ title }: { title: string }) {
  const [playing, setPlaying] = useState(false);
  return (
    <div className="techlit-player">
      <div aria-label={title} className="techlit-player__screen" role="img">
        {playing ? "Playing preview" : "Video preview"}
      </div>
      <div className="techlit-player__bar">
        <Button aria-label={playing ? "Pause" : "Play"} onClick={() => setPlaying(!playing)} variant="ghost">
          {playing ? "❚❚" : "▶"}
        </Button>
        <span>1×</span>
        <span style={{ flex: 1 }}>0:00 / 0:05</span>
        <Button aria-label="Mute" variant="ghost">
          ◼
        </Button>
        <Button aria-label="Fullscreen" variant="ghost">
          ⛶
        </Button>
      </div>
    </div>
  );
}

export function AudioWaveform({ seed = 16 }: { seed?: number }) {
  const bars = Array.from({ length: 36 }, (_, index) => {
    const height = 8 + ((index * 17 + seed) % 34);
    return <span key={index} style={{ height }} />;
  });
  return (
    <div aria-label="Audio waveform" className="techlit-waveform" role="img">
      {bars}
    </div>
  );
}
