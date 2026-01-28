import { useState, useMemo, useEffect } from "react";
import { Search, Filter, FileText, SlidersHorizontal } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";
import { PaperCard } from "@/components/papers/PaperCard";
import { Paper } from "@/types/paper";
import { API_URL } from "@/lib/api";

type ApiPaper = {
  id: number;
  subject: string;
  subject_code?: string;
  teacher: string;
  exam_type: string;
  slot?: string;
  file: string;
  file_name?: string;
  created_at?: string;
};

function toPaper(p: ApiPaper): Paper {
  const examType = p.exam_type as Paper["examType"];
  return {
    id: String(p.id),
    subject: p.subject,
    subject_code: p.subject_code,
    teacher: p.teacher || "—",
    slot: p.slot || "—",
    date: p.created_at || "",
    examType: examType ?? "CAT1",
    fileName: p.file_name || p.file,
    fileUrl: `${API_URL}/uploads/${p.file}`,
    uploadedAt: p.created_at || "",
    uploadedBy: "",
  };
}

export default function Dashboard() {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [subjectFilter, setSubjectFilter] = useState<string>("all");
  const [examTypeFilter, setExamTypeFilter] = useState<string>("all");
  const [showFilters, setShowFilters] = useState(false);
  const [subjects, setSubjects] = useState<Array<{code: string; name: string}>>([]);
  const [examTypes, setExamTypes] = useState<string[]>([]);

  useEffect(() => {
    // Fetch papers
    fetch(`${API_URL}/papers`)
      .then((res) => res.json())
      .then((data: ApiPaper[]) => {
        setPapers(data.map(toPaper));
        // Extract unique exam types from papers
        const uniqueExamTypes = Array.from(new Set(data.map(p => p.exam_type).filter(Boolean)));
        setExamTypes(uniqueExamTypes.sort());
      })
      .catch(() => setPapers([]))
      .finally(() => setLoading(false));
    
    // Fetch subjects from DB
    fetch(`${API_URL}/subjects`)
      .then((res) => res.json())
      .then((data) => {
        const subjectsList = Array.isArray(data) ? data : [];
        setSubjects(subjectsList);
      })
      .catch(() => setSubjects([]));
  }, []);

  const filteredPapers = useMemo(() => {
    return papers.filter((paper) => {
      const matchesSearch =
        paper.subject.toLowerCase().includes(searchQuery.toLowerCase()) ||
        paper.teacher.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (paper.subject_code && paper.subject_code.toLowerCase().includes(searchQuery.toLowerCase()));
      const matchesSubject = subjectFilter === "all" || paper.subject === subjectFilter;
      const matchesExamType = examTypeFilter === "all" || paper.examType === examTypeFilter;
      return matchesSearch && matchesSubject && matchesExamType;
    });
  }, [papers, searchQuery, subjectFilter, examTypeFilter]);

  const clearFilters = () => {
    setSearchQuery("");
    setSubjectFilter("all");
    setExamTypeFilter("all");
  };

  const hasActiveFilters = searchQuery || subjectFilter !== "all" || examTypeFilter !== "all";

  if (loading) {
    return (
      <div className="flex min-h-[200px] items-center justify-center">
        <p className="text-muted-foreground">Loading papers...</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
          <p className="text-muted-foreground">Browse and download question papers</p>
        </div>
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <FileText className="h-4 w-4" />
          {filteredPapers.length} papers found
        </div>
      </div>

      {/* Search and Filters */}
      <Card className="border-border shadow-card">
        <CardContent className="p-4">
          <div className="flex flex-col gap-4">
            {/* Search Bar */}
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder="Search by subject, code, or teacher..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10"
                />
              </div>
              <Button
                variant={showFilters ? "secondary" : "outline"}
                onClick={() => setShowFilters(!showFilters)}
                className="gap-2"
              >
                <SlidersHorizontal className="h-4 w-4" />
                <span className="hidden sm:inline">Filters</span>
              </Button>
            </div>

            {/* Filter Options */}
            {showFilters && (
              <div className="flex flex-col gap-3 animate-slide-up sm:flex-row sm:items-center">
                <div className="flex items-center gap-2">
                  <Filter className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm font-medium text-foreground">Filters:</span>
                </div>

                <Select value={subjectFilter} onValueChange={setSubjectFilter}>
                  <SelectTrigger className="w-full sm:w-[180px]">
                    <SelectValue placeholder="All Subjects" />
                  </SelectTrigger>
                  <SelectContent className="bg-popover">
                    <SelectItem value="all">All Subjects</SelectItem>
                    {subjects.map((subj) => (
                      <SelectItem key={subj.code || subj.name} value={subj.name}>
                        {subj.name} {subj.code ? `(${subj.code})` : ""}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                <Select value={examTypeFilter} onValueChange={setExamTypeFilter}>
                  <SelectTrigger className="w-full sm:w-[140px]">
                    <SelectValue placeholder="All Types" />
                  </SelectTrigger>
                  <SelectContent className="bg-popover">
                    <SelectItem value="all">All Types</SelectItem>
                    {examTypes.map((type) => (
                      <SelectItem key={type} value={type}>
                        {type}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {hasActiveFilters && (
                  <Button variant="ghost" onClick={clearFilters} className="text-sm">
                    Clear all
                  </Button>
                )}
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Papers List */}
      {filteredPapers.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filteredPapers.map((paper, index) => (
            <div
              key={paper.id}
              className="animate-slide-up"
              style={{ animationDelay: `${index * 50}ms` }}
            >
              <PaperCard paper={paper} />
            </div>
          ))}
        </div>
      ) : (
        <Card className="border-border shadow-card">
          <CardContent className="flex flex-col items-center justify-center py-16">
            <FileText className="h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-medium text-foreground">No papers found</h3>
            <p className="mt-1 text-sm text-muted-foreground">
              Try adjusting your search or filters
            </p>
            {hasActiveFilters && (
              <Button variant="outline" onClick={clearFilters} className="mt-4">
                Clear filters
              </Button>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
