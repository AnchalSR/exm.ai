import { useState, useEffect, useMemo, useCallback } from "react";
import { 
  FileText, TrendingUp, TrendingDown, Loader2, AlertCircle, RefreshCw,
  BarChart3, Sparkles, Brain, Target, Zap
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, 
  Cell, Area, AreaChart
} from "recharts";
import { AnalysisResult } from "@/types/paper";
import { API_URL } from "@/lib/api";

// Types
type AnalysisItem = { question: string; frequency: number };

type AnalysisResponse = {
  subject: string;
  questions: AnalysisItem[];
  total_papers?: number;
  total_questions?: number;
  message?: string;
};

interface TopicData {
  topic: string;
  frequency: number;
}

interface SubjectData {
  subject: string;
  subject_code?: string;
  paper_count: number;
  exam_types: number;
  slots: number;
}

interface SlotData {
  slot: string;
  paper_count: number;
  subjects: number;
}

interface TrendData {
  date: string;
  count: number;
}

interface PredictionData {
  likely_topics: string[];
  important_units: string[];
  frequent_questions: Array<{ question: string; frequency: number }>;
}

const COLORS = {
  primary: "#3b82f6",
  success: "#10b981",
  warning: "#f59e0b",
  danger: "#ef4444",
  accent: "#8b5cf6",
};

export default function Analysis() {
  // Question frequency analysis state (from original Analysis)
  const [subject, setSubject] = useState<string>("");
  const [data, setData] = useState<AnalysisResponse | null>(null);
  const [questionLoading, setQuestionLoading] = useState(false);
  const [questionError, setQuestionError] = useState<string | null>(null);

  // Analytics state (from Analytics page)
  const [selectedSubject, setSelectedSubject] = useState<string>("");
  const [selectedExamType, setSelectedExamType] = useState<string>("");
  const [geminiAnalysis, setGeminiAnalysis] = useState<AnalysisResult | null>(null);
  const [topicData, setTopicData] = useState<{ most_asked: TopicData[]; least_asked: TopicData[]; total_topics?: number } | null>(null);
  const [subjectData, setSubjectData] = useState<SubjectData[]>([]);
  const [slotData, setSlotData] = useState<SlotData[]>([]);
  const [trendData, setTrendData] = useState<TrendData[]>([]);
  const [predictions, setPredictions] = useState<PredictionData | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);
  const [subjects, setSubjects] = useState<Array<{code: string; name: string}>>([]);

  // Fetch subjects list
  useEffect(() => {
    if (!API_URL) {
      setAnalyticsError("API URL not configured. Please check your environment variables.");
      return;
    }

    fetch(`${API_URL}/subjects`)
      .then(res => {
        if (!res.ok) throw new Error('Failed to fetch subjects');
        return res.json();
      })
      .then(data => {
        const subjectsList = Array.isArray(data) ? data : [];
        setSubjects(subjectsList);
      })
      .catch((err) => {
        console.error('Error fetching subjects:', err);
        setSubjects([]);
        setAnalyticsError("Failed to load subjects. Please check if backend is running.");
      });
  }, []);

  // Sync selectedSubject with subject for question analysis
  useEffect(() => {
    if (selectedSubject && selectedSubject !== subject) {
      setSubject(selectedSubject);
    }
  }, [selectedSubject]);

  // Fetch question frequency analysis (original Analysis functionality)
  const fetchAnalysis = useCallback(async () => {
    const subjectValue = subject?.trim();
    if (!subjectValue) {
      setData(null);
      setQuestionError(null);
      setQuestionLoading(false);
      return;
    }

    setQuestionError(null);
    setQuestionLoading(true);

    try {
      const params = new URLSearchParams({ subject: subjectValue });
      const response = await fetch(`${API_URL}/analysis?${params}`);

      if (!response.ok) {
        const errorText = await response.text();
        let errorMsg = "Request failed.";
        try {
          const errorJson = JSON.parse(errorText);
          errorMsg = errorJson.detail || errorMsg;
        } catch {
          errorMsg = response.status === 400 ? "Invalid subject." : `Server error (${response.status})`;
        }
        throw new Error(errorMsg);
      }

      const body: AnalysisResponse = await response.json();
      // Handle case where backend returns empty response (no subject selected)
      if (body && body.message && body.message.includes("Please select")) {
        setData(null);
        return;
      }
      setData(body ?? null);
    } catch (err) {
      setData(null);
      setQuestionError(err instanceof Error ? err.message : "Failed to load analysis.");
      console.error("Analysis fetch error:", err);
    } finally {
      setQuestionLoading(false);
    }
  }, [subject]);

  // Fetch analytics data (from Analytics page)
  const fetchAnalytics = useCallback(async () => {
    if (!API_URL) {
      setAnalyticsError("API URL not configured. Please check your environment variables.");
      setAnalyticsLoading(false);
      return;
    }

    setAnalyticsLoading(true);
    setAnalyticsError(null);

    try {
      // Fetch topics
      const topicsParams = new URLSearchParams();
      if (selectedSubject) topicsParams.append("subject", selectedSubject);
      if (selectedExamType) topicsParams.append("exam_type", selectedExamType);
      const topicsRes = await fetch(`${API_URL}/analytics/topics?${topicsParams}`);
      if (topicsRes.ok) {
        const topics = await topicsRes.json();
        setTopicData(topics);
      }

      // Fetch subjects
      const subjectsRes = await fetch(`${API_URL}/analytics/subjects?limit=10`);
      if (subjectsRes.ok) {
        const subjects = await subjectsRes.json();
        setSubjectData(subjects.subjects || []);
      }

      // Fetch slots
      const slotsRes = await fetch(`${API_URL}/analytics/slots?limit=20`);
      if (slotsRes.ok) {
        const slots = await slotsRes.json();
        setSlotData(slots.slots || []);
      }

      // Fetch trends
      const trendsParams = new URLSearchParams();
      if (selectedSubject) trendsParams.append("subject", selectedSubject);
      if (selectedExamType) trendsParams.append("exam_type", selectedExamType);
      trendsParams.append("days", "30");
      const trendsRes = await fetch(`${API_URL}/analytics/trends?${trendsParams}`);
      if (trendsRes.ok) {
        const trends = await trendsRes.json();
        setTrendData(trends.trends || []);
      }

      // Fetch predictions if subject selected
      if (selectedSubject) {
        const predictRes = await fetch(`${API_URL}/analytics/predict?subject=${encodeURIComponent(selectedSubject)}`);
        if (predictRes.ok) {
          const predict = await predictRes.json();
          setPredictions(predict);
        }

        // Fetch Gemini analysis
        const geminiRes = await fetch(`${API_URL}/analyze?subject=${encodeURIComponent(selectedSubject)}`);
        if (geminiRes.ok) {
          const analysis: AnalysisResult = await geminiRes.json();
          setGeminiAnalysis(analysis);
        }
      }
    } catch (err) {
      setAnalyticsError(err instanceof Error ? err.message : "Failed to load analytics");
    } finally {
      setAnalyticsLoading(false);
    }
  }, [selectedSubject, selectedExamType]);

  // Fetch analytics on mount and when filters change
  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  // Fetch question analysis when subject changes
  useEffect(() => {
    if (!subject || !subject.trim()) {
      setData(null);
      setQuestionError(null);
      setQuestionLoading(false);
      return;
    }

    const timeoutId = setTimeout(() => {
      fetchAnalysis();
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [subject, fetchAnalysis]);

  const handleRetry = () => {
    if (subject && subject.trim()) {
      fetchAnalysis();
    }
    fetchAnalytics();
  };

  // Show error state if API URL is missing
  if (!API_URL) {
    return (
      <div className="flex items-center justify-center min-h-[400px] p-4">
        <Alert variant="destructive" className="max-w-md">
          <AlertDescription>
            API URL not configured. Please set VITE_API_URL in your .env file.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  // Show loading state on initial load
  if (analyticsLoading && !topicData && !subjectData.length && !slotData.length && !analyticsError) {
    return (
      <div className="flex items-center justify-center min-h-[400px] p-4">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading analysis...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-primary via-accent to-primary bg-clip-text text-transparent">
            Analysis & Analytics
          </h1>
          <p className="text-muted-foreground mt-1">AI-powered insights and question frequency analysis</p>
        </div>
        <div className="flex gap-2">
          <Select 
            value={selectedSubject} 
            onValueChange={(value) => {
              setSelectedSubject(value);
              setSubject(value);
            }}
          >
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Select Subject" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="">All Subjects</SelectItem>
              {subjects.map((s) => (
                <SelectItem key={s.code || s.name} value={s.name}>
                  {s.name} {s.code ? `(${s.code})` : ""}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button onClick={handleRetry} disabled={analyticsLoading || questionLoading} variant="outline" size="icon">
            <RefreshCw className={`h-4 w-4 ${(analyticsLoading || questionLoading) ? "animate-spin" : ""}`} />
          </Button>
        </div>
      </div>

      {/* Error Messages */}
      {analyticsError && (
        <Alert variant="destructive" className="mb-4">
          <AlertDescription>{analyticsError}</AlertDescription>
        </Alert>
      )}

      {questionError && (
        <Alert variant="destructive" className="mb-4">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{questionError}</AlertDescription>
        </Alert>
      )}

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="border-primary/20 bg-gradient-to-br from-primary/10 to-primary/5">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Papers</p>
                <p className="text-2xl font-bold">{subjectData.reduce((sum, s) => sum + s.paper_count, 0)}</p>
              </div>
              <BarChart3 className="h-8 w-8 text-primary" />
            </div>
          </CardContent>
        </Card>
        <Card className="border-success/20 bg-gradient-to-br from-success/10 to-success/5">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Subjects</p>
                <p className="text-2xl font-bold">{subjectData.length}</p>
              </div>
              <Target className="h-8 w-8 text-success" />
            </div>
          </CardContent>
        </Card>
        <Card className="border-accent/20 bg-gradient-to-br from-accent/10 to-accent/5">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Topics Tracked</p>
                <p className="text-2xl font-bold">{topicData?.total_topics || 0}</p>
              </div>
              <Zap className="h-8 w-8 text-accent" />
            </div>
          </CardContent>
        </Card>
        <Card className="border-warning/20 bg-gradient-to-br from-warning/10 to-warning/5">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Slots</p>
                <p className="text-2xl font-bold">{slotData.length}</p>
              </div>
              <Brain className="h-8 w-8 text-warning" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs defaultValue="questions" className="space-y-4">
        <TabsList>
          <TabsTrigger value="questions">Question Frequency</TabsTrigger>
          <TabsTrigger value="topics">Topics</TabsTrigger>
          <TabsTrigger value="subjects">Subjects</TabsTrigger>
          <TabsTrigger value="slots">Slots</TabsTrigger>
          <TabsTrigger value="trends">Trends</TabsTrigger>
          <TabsTrigger value="ai">AI Insights</TabsTrigger>
        </TabsList>

        {/* Question Frequency Tab (Original Analysis) */}
        <TabsContent value="questions" className="space-y-4">
          <Card className="border-border shadow-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-primary" />
                Top Frequent Questions
              </CardTitle>
              <CardDescription>
                {subject 
                  ? `Top 20 recurring questions for ${subject}`
                  : "Select a subject to analyze top 20 recurring questions from uploaded papers."
                }
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {!subject && !questionLoading && (
                <div className="flex flex-col items-center justify-center py-16">
                  <FileText className="h-12 w-12 text-muted-foreground mb-4" />
                  <h3 className="text-lg font-medium text-foreground mb-2">No Subject Selected</h3>
                  <p className="text-sm text-muted-foreground text-center max-w-md">
                    Please select a subject from the dropdown above to view question analysis.
                  </p>
                </div>
              )}

              {questionLoading && !data && (
                <div className="flex items-center justify-center py-16">
                  <div className="flex flex-col items-center gap-3">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    <p className="text-sm text-muted-foreground">Analyzing papers...</p>
                  </div>
                </div>
              )}

              {data && (
                <>
                  {data.total_papers !== undefined && (
                    <div className="flex flex-wrap gap-2 text-sm text-muted-foreground">
                      <Badge variant="outline">
                        {data.total_papers} paper{data.total_papers !== 1 ? "s" : ""} analyzed
                      </Badge>
                      {data.total_questions !== undefined && (
                        <Badge variant="outline">
                          {data.total_questions} total question{data.total_questions !== 1 ? "s" : ""}
                        </Badge>
                      )}
                    </div>
                  )}

                  {Array.isArray(data.questions) && data.questions.length > 0 ? (
                    <div className="overflow-x-auto rounded-md border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-12">#</TableHead>
                            <TableHead>Question</TableHead>
                            <TableHead className="w-32 text-right">Frequency</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {data.questions.map((item, idx) => (
                            <TableRow key={`${idx}-${item.frequency}-${item.question.substring(0, 20)}`}>
                              <TableCell className="font-mono text-muted-foreground">
                                {idx + 1}
                              </TableCell>
                              <TableCell className="max-w-2xl">
                                <div className="truncate" title={item.question ?? ""}>
                                  {item.question ?? "—"}
                                </div>
                              </TableCell>
                              <TableCell className="text-right">
                                <Badge variant="secondary" className="font-medium">
                                  {item.frequency ?? 0}x
                                </Badge>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  ) : (
                    <div className="py-12 text-center">
                      <FileText className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
                      <p className="text-sm text-muted-foreground mb-2">
                        No questions found for this subject.
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Upload PDF papers with this subject to enable analysis.
                      </p>
                    </div>
                  )}
                </>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Topics Tab */}
        <TabsContent value="topics" className="space-y-4">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Most Asked Topics */}
            <Card className="border-border shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-success" />
                  Most Asked Topics
                </CardTitle>
                <CardDescription>Topics appearing most frequently in exams</CardDescription>
              </CardHeader>
              <CardContent>
                {analyticsLoading ? (
                  <div className="flex items-center justify-center h-[300px]">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : topicData?.most_asked && topicData.most_asked.length > 0 ? (
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={topicData.most_asked.slice(0, 10)} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                        <XAxis type="number" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                        <YAxis
                          dataKey="topic"
                          type="category"
                          stroke="hsl(var(--muted-foreground))"
                          fontSize={12}
                          width={100}
                        />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: "hsl(var(--popover))",
                            border: "1px solid hsl(var(--border))",
                          }}
                        />
                        <Bar dataKey="frequency" radius={[0, 4, 4, 0]}>
                          {topicData.most_asked.slice(0, 10).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS.success} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-[300px] text-muted-foreground">
                    No topic data available
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Least Asked Topics */}
            <Card className="border-border shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingDown className="h-5 w-5 text-destructive" />
                  Least Asked Topics
                </CardTitle>
                <CardDescription>Topics appearing less frequently</CardDescription>
              </CardHeader>
              <CardContent>
                {analyticsLoading ? (
                  <div className="flex items-center justify-center h-[300px]">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : topicData?.least_asked && topicData.least_asked.length > 0 ? (
                  <div className="h-[300px]">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={topicData.least_asked.slice(0, 10)} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                        <XAxis type="number" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                        <YAxis
                          dataKey="topic"
                          type="category"
                          stroke="hsl(var(--muted-foreground))"
                          fontSize={12}
                          width={100}
                        />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: "hsl(var(--popover))",
                            border: "1px solid hsl(var(--border))",
                          }}
                        />
                        <Bar dataKey="frequency" radius={[0, 4, 4, 0]}>
                          {topicData.least_asked.slice(0, 10).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS.danger} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-[300px] text-muted-foreground">
                    No topic data available
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Subjects Tab */}
        <TabsContent value="subjects" className="space-y-4">
          <Card className="border-border shadow-lg">
            <CardHeader>
              <CardTitle>Subject Statistics</CardTitle>
              <CardDescription>Paper count and distribution by subject</CardDescription>
            </CardHeader>
            <CardContent>
              {analyticsLoading ? (
                <div className="flex items-center justify-center h-[400px]">
                  <Loader2 className="h-6 w-6 animate-spin" />
                </div>
              ) : subjectData.length > 0 ? (
                <div className="h-[400px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={subjectData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis
                        dataKey="subject"
                        stroke="hsl(var(--muted-foreground))"
                        fontSize={12}
                        angle={-45}
                        textAnchor="end"
                        height={100}
                      />
                      <YAxis stroke="hsl(var(--muted-foreground))" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "hsl(var(--popover))",
                          border: "1px solid hsl(var(--border))",
                        }}
                      />
                      <Bar dataKey="paper_count" fill={COLORS.primary} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex items-center justify-center h-[400px] text-muted-foreground">
                  No subject data available
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Slots Tab */}
        <TabsContent value="slots" className="space-y-4">
          <Card className="border-border shadow-lg">
            <CardHeader>
              <CardTitle>Slot Distribution</CardTitle>
              <CardDescription>Paper count by slot</CardDescription>
            </CardHeader>
            <CardContent>
              {analyticsLoading ? (
                <div className="flex items-center justify-center h-[400px]">
                  <Loader2 className="h-6 w-6 animate-spin" />
                </div>
              ) : slotData.length > 0 ? (
                <div className="h-[400px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={slotData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis dataKey="slot" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                      <YAxis stroke="hsl(var(--muted-foreground))" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "hsl(var(--popover))",
                          border: "1px solid hsl(var(--border))",
                        }}
                      />
                      <Bar dataKey="paper_count" fill={COLORS.accent} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex items-center justify-center h-[400px] text-muted-foreground">
                  No slot data available
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Trends Tab */}
        <TabsContent value="trends" className="space-y-4">
          <Card className="border-border shadow-lg">
            <CardHeader>
              <CardTitle>Upload Trends</CardTitle>
              <CardDescription>Paper uploads over the last 30 days</CardDescription>
            </CardHeader>
            <CardContent>
              {analyticsLoading ? (
                <div className="flex items-center justify-center h-[400px]">
                  <Loader2 className="h-6 w-6 animate-spin" />
                </div>
              ) : trendData.length > 0 ? (
                <div className="h-[400px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={trendData}>
                      <defs>
                        <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor={COLORS.primary} stopOpacity={0.8} />
                          <stop offset="95%" stopColor={COLORS.primary} stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis dataKey="date" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                      <YAxis stroke="hsl(var(--muted-foreground))" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "hsl(var(--popover))",
                          border: "1px solid hsl(var(--border))",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="count"
                        stroke={COLORS.primary}
                        fillOpacity={1}
                        fill="url(#colorCount)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex items-center justify-center h-[400px] text-muted-foreground">
                  No trend data available
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* AI Insights Tab */}
        <TabsContent value="ai" className="space-y-4">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Gemini Analysis */}
            <Card className="border-primary/20 bg-primary/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="h-5 w-5 text-primary" />
                  Gemini AI Analysis
                </CardTitle>
                <CardDescription>
                  {selectedSubject ? `Analysis for ${selectedSubject}` : "Select a subject to analyze"}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {!selectedSubject ? (
                  <div className="text-center py-8 text-muted-foreground">
                    Please select a subject to view AI analysis
                  </div>
                ) : analyticsLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : geminiAnalysis ? (
                  <div className="space-y-4">
                    {geminiAnalysis.most_frequent_questions && geminiAnalysis.most_frequent_questions.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Most Frequent Questions</h3>
                        <div className="space-y-1">
                          {geminiAnalysis.most_frequent_questions.slice(0, 5).map((q, idx) => (
                            <div key={idx} className="text-sm flex items-center gap-2">
                              <Badge variant="outline">{q.frequency}x</Badge>
                              <span className="text-muted-foreground truncate">{q.question}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                    {geminiAnalysis.repeated_topics && geminiAnalysis.repeated_topics.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Repeated Topics</h3>
                        <div className="flex flex-wrap gap-2">
                          {geminiAnalysis.repeated_topics.map((topic, idx) => (
                            <Badge key={idx} variant="secondary">{topic}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                    {geminiAnalysis.important_units && geminiAnalysis.important_units.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Important Units</h3>
                        <div className="flex flex-wrap gap-2">
                          {geminiAnalysis.important_units.map((unit, idx) => (
                            <Badge key={idx} variant="outline">{unit}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    No analysis available
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Predictions */}
            <Card className="border-accent/20 bg-accent/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Brain className="h-5 w-5 text-accent" />
                  AI Predictions
                </CardTitle>
                <CardDescription>Likely topics and important units</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {!selectedSubject ? (
                  <div className="text-center py-8 text-muted-foreground">
                    Select a subject for predictions
                  </div>
                ) : analyticsLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : predictions ? (
                  <div className="space-y-4">
                    {predictions.likely_topics && predictions.likely_topics.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Likely Topics</h3>
                        <div className="flex flex-wrap gap-2">
                          {predictions.likely_topics.map((topic, idx) => (
                            <Badge key={idx} variant="default">{topic}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                    {predictions.important_units && predictions.important_units.length > 0 && (
                      <div>
                        <h3 className="font-semibold mb-2">Important Units</h3>
                        <div className="flex flex-wrap gap-2">
                          {predictions.important_units.map((unit, idx) => (
                            <Badge key={idx} variant="secondary">{unit}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    No predictions available
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
