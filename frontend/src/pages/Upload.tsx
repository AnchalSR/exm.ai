import { useState, useRef, useCallback, useEffect } from "react";
import {
  Upload as UploadIcon,
  FileText,
  X,
  Calendar,
  User,
  Clock,
  BookOpen,
  Camera,
  Sparkles,
  Code,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { useToast } from "@/hooks/use-toast";
// Removed mock data - all data comes from DB/API
import { API_URL } from "@/lib/api";

export default function Upload() {
  const [subject, setSubject] = useState("");
  const [subjectCode, setSubjectCode] = useState("");
  const [teacher, setTeacher] = useState("");
  const [slot, setSlot] = useState("");
  const [date, setDate] = useState("");
  const [examType, setExamType] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [autoDetect, setAutoDetect] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [subjects, setSubjects] = useState<Array<{code: string; name: string}>>([]);
  const [subjectSearch, setSubjectSearch] = useState("");
  const [filteredSubjects, setFilteredSubjects] = useState<Array<{code: string; name: string}>>([]);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const { toast } = useToast();

  const handleCameraCapture = useCallback(() => {
    if (cameraInputRef.current) {
      cameraInputRef.current.click();
    }
  }, []);

  const handleCameraChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const cameraFile = e.target.files[0];
      if (validateFile(cameraFile)) {
        setFile(cameraFile);
        if (autoDetect) {
          toast({
            title: "Camera capture",
            description: "AI will attempt to extract subject and slot information",
          });
        }
      }
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (validateFile(droppedFile)) {
        setFile(droppedFile);
      }
    }
  };

  const validateFile = (file: File): boolean => {
    const validTypes = [
      "application/pdf",
      "image/jpeg",
      "image/png",
      "image/jpg",
    ];

    if (!validTypes.includes(file.type)) {
      toast({
        title: "Invalid file type",
        description: "Upload PDF / JPG / PNG only",
        variant: "destructive",
      });
      return false;
    }

    if (file.size > 10 * 1024 * 1024) {
      toast({
        title: "File too large",
        description: "Max file size is 10MB",
        variant: "destructive",
      });
      return false;
    }

    return true;
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      if (validateFile(selectedFile)) {
        setFile(selectedFile);
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!file) {
      toast({
        title: "No file selected",
        description: "Please upload a question paper",
        variant: "destructive",
      });
      return;
    }

    if (!autoDetect && !subject.trim()) {
      toast({
        title: "Missing subject",
        description: "Please select a subject or enable auto-detect",
        variant: "destructive",
      });
      return;
    }

    const formData = new FormData();
    if (subject.trim()) formData.append("subject", subject.trim());
    if (subjectCode.trim()) formData.append("subject_code", subjectCode.trim());
    if (teacher.trim()) formData.append("teacher", teacher.trim());
    if (examType) formData.append("exam_type", examType);
    if (slot.trim()) formData.append("slot", slot.trim());
    formData.append("auto_detect", String(autoDetect));
    formData.append("file", file);

    setIsUploading(true);

    try {
      const res = await fetch(`${API_URL}/upload`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        let msg = "Backend error";
        try {
          const body = await res.json();
          if (body.detail) {
            const details = Array.isArray(body.detail)
              ? body.detail.map((d: { msg?: string }) => d.msg).filter(Boolean)
              : [body.detail];
            msg = details.join(", ") || msg;
          } else if (body.message) {
            msg = body.message;
          }
        } catch {
          msg = res.status === 422
            ? "Invalid form data"
            : `Request failed (${res.status})`;
        }
        toast({
          title: "Upload failed",
          description: msg,
          variant: "destructive",
        });
        return;
      }

      const data = await res.json();
      
      if (data.auto_detected?.subject && data.subject) {
        setSubject(data.subject);
      }
      if (data.auto_detected?.subject_code && data.subject_code) {
        setSubjectCode(data.subject_code);
      }
      if (data.auto_detected?.slots && data.auto_detected.slots.length > 0) {
        setSlot(data.auto_detected.slots[0]);
      }

      toast({
        title: "Upload successful",
        description: data.filename
          ? `Saved as ${data.filename}${data.auto_detected?.subject ? " (AI detected subject)" : ""}`
          : "Paper uploaded.",
        variant: "default",
      });

      setSubject("");
      setSubjectCode("");
      setTeacher("");
      setSlot("");
      setDate("");
      setExamType("");
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (cameraInputRef.current) cameraInputRef.current.value = "";
    } catch (err) {
      console.error(err);
      const isNetwork = err instanceof TypeError && err.message.includes("fetch");
      toast({
        title: "Upload failed",
        description: isNetwork
          ? "Cannot reach server. Is the backend running?"
          : "Something went wrong.",
        variant: "destructive",
      });
    } finally {
      setIsUploading(false);
    }
  };

  // Fetch subjects from DB on mount
  useEffect(() => {
    fetch(`${API_URL}/subjects`)
      .then((res) => res.json())
      .then((data) => {
        const subjectsList = Array.isArray(data) ? data : [];
        setSubjects(subjectsList);
        setFilteredSubjects(subjectsList);
      })
      .catch(() => {
        setSubjects([]);
        setFilteredSubjects([]);
      });
  }, []);

  // Filter subjects based on search
  useEffect(() => {
    if (!subjectSearch.trim()) {
      setFilteredSubjects(subjects);
      return;
    }
    const searchLower = subjectSearch.toLowerCase();
    const filtered = subjects.filter(
      (s) =>
        s.name.toLowerCase().includes(searchLower) ||
        (s.code && s.code.toLowerCase().includes(searchLower))
    );
    setFilteredSubjects(filtered);
  }, [subjectSearch, subjects]);

  // Handle subject selection from autocomplete
  const handleSubjectSelect = (selectedSubject: {code: string; name: string}) => {
    setSubject(selectedSubject.name);
    setSubjectCode(selectedSubject.code || "");
    setSubjectSearch(selectedSubject.name);
  };

  const removeFile = () => {
    setFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (cameraInputRef.current) cameraInputRef.current.value = "";
  };

  return (
    <div className="mx-auto max-w-2xl animate-fade-in">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Upload Question Paper</h1>
        <p className="text-muted-foreground">
          Upload PDF or images. Use AI auto-detect for automatic extraction.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <UploadIcon className="h-5 w-5" />
            Paper Details
          </CardTitle>
          <CardDescription>
            Fill details manually or enable AI auto-detection
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Auto-detect Toggle */}
            <div className="flex items-center justify-between rounded-lg border border-border p-4">
              <div className="flex items-center gap-3">
                <Sparkles className="h-5 w-5 text-primary" />
                <div>
                  <Label htmlFor="auto-detect" className="font-medium">
                    AI Auto-Detection
                  </Label>
                  <p className="text-xs text-muted-foreground">
                    Automatically extract subject, code, and slot from file
                  </p>
                </div>
              </div>
              <Switch
                id="auto-detect"
                checked={autoDetect}
                onCheckedChange={setAutoDetect}
              />
            </div>

            {/* Upload Box */}
            <div
              className={`relative rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
                dragActive
                  ? "border-primary bg-primary/5"
                  : file
                  ? "border-green-500 bg-green-50 dark:bg-green-950"
                  : "border-border"
              }`}
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
            >
              {file ? (
                <div className="flex items-center justify-center gap-3">
                  <FileText className="h-10 w-10 text-green-500" />
                  <div>
                    <p className="font-medium">{file.name}</p>
                    <p className="text-sm text-muted-foreground">
                      {(file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    onClick={removeFile}
                  >
                    <X />
                  </Button>
                </div>
              ) : (
                <div>
                  <UploadIcon className="mx-auto h-12 w-12 text-muted-foreground" />
                  <p className="mt-2 text-sm">
                    Drop file,{" "}
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="text-primary underline"
                    >
                      browse
                    </button>
                    , or{" "}
                    <button
                      type="button"
                      onClick={handleCameraCapture}
                      className="text-primary underline"
                    >
                      capture
                    </button>
                  </p>
                  <p className="text-xs text-muted-foreground">
                    PDF / Images (10MB max)
                  </p>
                </div>
              )}

              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={handleFileChange}
                className="hidden"
              />
              <input
                ref={cameraInputRef}
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handleCameraChange}
                className="hidden"
              />
            </div>

            {/* Form Fields */}
            <div className="grid gap-4 sm:grid-cols-2">
              {/* Subject - Dynamic Autocomplete */}
              <div className="relative">
                <Label>
                  <BookOpen className="inline mr-2 h-4 w-4" />
                  Subject {!autoDetect && <span className="text-destructive">*</span>}
                </Label>
                <Input
                  value={autoDetect ? subject : subjectSearch}
                  onChange={(e) => {
                    if (!autoDetect) {
                      setSubjectSearch(e.target.value);
                      setSubject(e.target.value);
                    }
                  }}
                  onFocus={() => {
                    if (!autoDetect && subjectSearch) {
                      setFilteredSubjects(subjects.filter(
                        (s) =>
                          s.name.toLowerCase().includes(subjectSearch.toLowerCase()) ||
                          (s.code && s.code.toLowerCase().includes(subjectSearch.toLowerCase()))
                      ));
                    }
                  }}
                  placeholder="Type to search or enter new subject"
                  disabled={autoDetect}
                  className="bg-background/50"
                />
                {!autoDetect && filteredSubjects.length > 0 && subjectSearch && (
                  <div className="absolute z-50 w-full mt-1 bg-popover border border-border rounded-md shadow-lg max-h-60 overflow-auto">
                    {filteredSubjects.slice(0, 10).map((subj) => (
                      <div
                        key={subj.code || subj.name}
                        className="px-4 py-2 hover:bg-accent cursor-pointer"
                        onClick={() => handleSubjectSelect(subj)}
                      >
                        <div className="font-medium">{subj.name}</div>
                        {subj.code && (
                          <div className="text-xs text-muted-foreground">{subj.code}</div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
                {autoDetect && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Will be auto-detected from file
                  </p>
                )}
              </div>

              {/* Subject Code */}
              <div>
                <Label>
                  <Code className="inline mr-2 h-4 w-4" />
                  Subject Code
                </Label>
                <Input
                  value={subjectCode}
                  onChange={(e) => setSubjectCode(e.target.value.toUpperCase())}
                  placeholder="e.g., CS301, CSE3011"
                  disabled={autoDetect}
                />
                {autoDetect && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Will be auto-detected from file
                  </p>
                )}
              </div>

              {/* Teacher */}
              <div>
                <Label>
                  <User className="inline mr-2 h-4 w-4" />
                  Teacher
                </Label>
                <Input
                  value={teacher}
                  onChange={(e) => setTeacher(e.target.value)}
                  placeholder="Teacher name"
                />
              </div>

              {/* Slot - Free text input */}
              <div>
                <Label>
                  <Clock className="inline mr-2 h-4 w-4" />
                  Slot
                </Label>
                <Input
                  value={slot}
                  onChange={(e) => setSlot(e.target.value.toUpperCase())}
                  placeholder="e.g., A11, B21, C14"
                  disabled={autoDetect}
                  className="bg-background/50"
                />
                {autoDetect && (
                  <p className="text-xs text-muted-foreground mt-1">
                    Will be auto-detected from timetable images
                  </p>
                )}
              </div>

              {/* Date */}
              <div>
                <Label>
                  <Calendar className="inline mr-2 h-4 w-4" />
                  Date
                </Label>
                <Input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
              </div>

              {/* Exam Type */}
              <div>
                <Label>Exam Type</Label>
                <Input
                  value={examType}
                  onChange={(e) => setExamType(e.target.value)}
                  placeholder="e.g., CAT-1, CAT-2, FAT, Quiz, Supplementary"
                  className="bg-background/50"
                />
              </div>
            </div>

            {/* Submit */}
            <Button type="submit" className="w-full" disabled={isUploading}>
              {isUploading ? "Uploading..." : "Upload Paper"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
