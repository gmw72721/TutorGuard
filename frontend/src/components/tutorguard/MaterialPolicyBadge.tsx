import { Badge } from "../ui/Badge";

interface MaterialPolicyBadgeProps {
  policy: string;
  className?: string;
}

const formatText = (text: string) => {
  if (!text) return "";
  return text.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
};

export function MaterialPolicyBadge({ policy, className }: MaterialPolicyBadgeProps) {
  const label = formatText(policy);
  if (policy === "never_expose") {
    return <Badge variant="red" className={className}>{label}</Badge>;
  }
  if (policy === "tutor_policy_only" || policy.includes("do_not_quote")) {
    return <Badge variant="orange" className={className}>{label}</Badge>;
  }
  return <Badge variant="green" className={className}>{label}</Badge>;
}
