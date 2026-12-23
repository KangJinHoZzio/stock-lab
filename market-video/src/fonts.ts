import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

export const TEXT = "Plex KR";
export const NUM = "Plex Condensed, Plex KR";

loadFont({
  family: "Plex KR",
  weight: "500",
  url: staticFile("fonts/IBMPlexSansKR-Medium.ttf"),
});
loadFont({
  family: "Plex KR",
  weight: "700",
  url: staticFile("fonts/IBMPlexSansKR-Bold.ttf"),
});
loadFont({
  family: "Plex Condensed",
  weight: "600",
  url: staticFile("fonts/IBMPlexSansCondensed-SemiBold.ttf"),
});
