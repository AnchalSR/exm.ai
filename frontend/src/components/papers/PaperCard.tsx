import { FileText, Calendar, User, Clock, Download, Code } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Paper } from "@/types/paper";
import { format } from "date-fns";

interface PaperCardProps {
  paper: Paper;
}

const examTypeBadgeVariant: Record<Paper["examType"], "default" | "secondary" | "destructive" | "outline"> = {
  CAT1: "default",
  CAT2: "secondary",
  FAT: "destructive",
  Quiz: "outline",
};

export function PaperCard({ paper }: PaperCardProps) {
  const downloadUrl = paper.fileUrl || `/uploads/${paper.fileName}`;
  const displaySlot = paper.slot && paper.slot !== "—" ? `Slot ${paper.slot}` : "—";
  const displayDate = paper.date
    ? format(new Date(paper.date), "MMM d, yyyy")
    : "—";

  return (
    <Card className="group border-border shadow-card transition-all hover:shadow-card-hover">
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3 flex-1 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
              <FileText className="h-5 w-5 text-primary" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-start gap-2">
                <h3 className="font-semibold text-foreground truncate">{paper.subject}</h3>
                {paper.subject_code && (
                  <Badge variant="outline" className="shrink-0 text-xs">
                    <Code className="h-3 w-3 mr-1" />
                    {paper.subject_code}
                  </Badge>
                )}
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                {paper.teacher && (
                  <span className="flex items-center gap-1">
                    <User className="h-3 w-3" />
                    {paper.teacher}
                  </span>
                )}
                {paper.slot && paper.slot !== "—" && (
                  <span className="flex items-center gap-1">
                    <Clock className="h-3 w-3" />
                    {displaySlot}
                  </span>
                )}
              </div>
              {paper.date && (
                <div className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
                  <Calendar className="h-3 w-3" />
                  {displayDate}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-col items-end gap-2 shrink-0">
            <Badge variant={examTypeBadgeVariant[paper.examType]}>{paper.examType}</Badge>
            <Button
              size="sm"
              variant="ghost"
              asChild
              className="gap-1 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100"
            >
              <a href={downloadUrl} target="_blank" rel="noopener noreferrer">
                <Download className="h-4 w-4" />
                Download
              </a>
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
