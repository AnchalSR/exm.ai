import { useEffect, useState } from "react";
import { Users } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { API_URL, trackVisitor } from "@/lib/api";

export function VisitorCounter() {
  const [stats, setStats] = useState<{
    total_visitors: number;
    today_unique: number;
    today_total: number;
  } | null>(null);

  useEffect(() => {
    // Track this visit
    trackVisitor();

    // Fetch visitor stats
    fetch(`${API_URL}/visitors`)
      .then((res) => res.json())
      .then((data) => setStats(data))
      .catch(() => {
        // Silent fail
      });
  }, []);

  if (!stats) return null;

  return (
    <Badge variant="outline" className="gap-1.5">
      <Users className="h-3 w-3" />
      <span className="text-xs">
        {stats.today_unique} online • {stats.total_visitors} total
      </span>
    </Badge>
  );
}
