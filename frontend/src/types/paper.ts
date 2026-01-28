export interface Paper {
  id: string;
  subject: string;
  subject_code?: string;
  teacher: string;
  slot: string;
  date: string;
  examType: 'CAT1' | 'CAT2' | 'FAT' | 'Quiz';
  fileName: string;
  fileUrl: string;
  uploadedAt: string;
  uploadedBy: string;
}

export interface TopicAnalytics {
  topic: string;
  frequency: number;
}

export interface User {
  id: string;
  email: string;
  name: string;
}

export interface Subject {
  code: string;
  name: string;
}

export interface AnalysisResult {
  subject: string;
  most_frequent_questions: Array<{ question: string; frequency: number }>;
  repeated_topics: string[];
  important_units: string[];
  summary: string;
  total_papers?: number;
}
