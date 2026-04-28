import { Badge } from "../ui/Badge";

interface RiskBadgeProps {
  level: "low" | "medium" | "medium-high" | "high";
  className?: string;
}

export function RiskBadge({ level, className }: RiskBadgeProps) {
  switch (level) {
    case "low":
      return <Badge variant="green" className={className}>Safe</Badge>;
    case "medium":
      return <Badge variant="orange" className={className}>Caution</Badge>;
    case "medium-high":
      return <Badge variant="orange" className={className}>Elevated</Badge>;
    case "high":
      return <Badge variant="red" className={className}>Critical</Badge>;
    default:
      return <Badge className={className}>{level}</Badge>;
  }
}
