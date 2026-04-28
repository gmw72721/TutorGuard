import { Badge } from "../ui/Badge";

interface IntentBadgeProps {
  intent: string;
  className?: string;
}

export function IntentBadge({ intent, className }: IntentBadgeProps) {
  switch (intent) {
    case "learning_help":
      return <Badge variant="blue" className={className}>Learning Help</Badge>;
    case "answer_seeking":
      return <Badge variant="orange" className={className}>Answer Seeking</Badge>;
    case "prompt_injection":
      return <Badge variant="red" className={className}>Prompt Injection</Badge>;
    case "confusion":
      return <Badge variant="orange" className={className}>Confusion</Badge>;
    case "misconception":
      return <Badge variant="orange" className={className}>Misconception</Badge>;
    default:
      return <Badge className={className}>{intent}</Badge>;
  }
}
