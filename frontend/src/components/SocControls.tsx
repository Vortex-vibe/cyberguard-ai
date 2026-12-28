"use client";
import { createContext, useContext, useState, type ReactNode } from "react";

export type RangeKey = "15M" | "1H" | "24H" | "7D";
export const RANGE_MINUTES: Record<RangeKey, number> = { "15M": 15, "1H": 60, "24H": 1440, "7D": 10080 };
interface SocState {
  search: string; setSearch: (v: string) => void;
  range: RangeKey; setRange: (v: RangeKey) => void; minutes: number;
  protocol: string; setProtocol: (v: string) => void;
  liveStream: boolean; setLiveStream: (v: boolean) => void;
}
const Ctx = createContext<SocState>({
  search: "", setSearch: () => {}, range: "1H", setRange: () => {}, minutes: 60,
  protocol: "all", setProtocol: () => {}, liveStream: true, setLiveStream: () => {},
});
export const useSocControls = () => useContext(Ctx);
export function SocControlsProvider({ children }: { children: ReactNode }) {
  const [search, setSearch] = useState("");
  const [range, setRange] = useState<RangeKey>("1H");
  const [protocol, setProtocol] = useState("all");
  const [liveStream, setLiveStream] = useState(true);
  return (
    <Ctx.Provider value={{ search, setSearch, range, setRange, minutes: RANGE_MINUTES[range],
      protocol, setProtocol, liveStream, setLiveStream }}>
      {children}
    </Ctx.Provider>
  );
}
