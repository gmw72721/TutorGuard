import { Badge } from "../ui/Badge";

interface InteractionStatusBadgeProps {
  downgraded?: boolean;
  prevented?: boolean;
  className?: string;
}

export function InteractionStatusBadge({ downgraded, prevented, className }: InteractionStatusBadgeProps) {
  if (prevented) {
    return <Badge variant="red" className={className}>Prevented</Badge>;
  }
  if (downgraded) {
    return <Badge variant="orange" className={className}>Downgraded</Badge>;
  }
  return null;
}
