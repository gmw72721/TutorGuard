import { Badge } from "../ui/Badge";
import type { HelpLevel } from "../../types/tutorguard";

interface HelpLevelBadgeProps {
  level: HelpLevel;
  className?: string;
}

const levelLabels: Record<HelpLevel, string> = {
  1: "Level 1",
  2: "Level 2",
  3: "Level 3",
  4: "Level 4",
};

export function HelpLevelBadge({ level, className }: HelpLevelBadgeProps) {
  // Mockup shows blue/purple for help level badges. Let's use blue default.
  return (
    <Badge variant="blue" className={className}>
      {levelLabels[level]}
    </Badge>
  );
}
