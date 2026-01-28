import { Mail, Linkedin, Github } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function Contact() {
  const CONTACT_EMAIL = import.meta.env.VITE_CONTACT_EMAIL || "anchalverma772@gmail.com";

  return (
    <div className="animate-fade-in space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-3xl font-bold bg-gradient-to-r from-primary via-accent to-primary bg-clip-text text-transparent">
          About / Contact
        </h1>
        <p className="text-muted-foreground mt-1">
          Get in touch - I'd love to hear from you!
        </p>
      </div>

      <Card className="border-primary/20 bg-gradient-to-br from-primary/5 to-transparent glass-dark">
        <CardHeader>
          <CardTitle>Contact Information</CardTitle>
          <CardDescription>Reach out through these channels</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-start gap-3 p-4 rounded-lg bg-background/30 border border-primary/20 hover:border-primary/40 transition-colors">
            <Mail className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div className="flex-1">
              <p className="font-medium text-foreground">Email</p>
              <a 
                href={`mailto:${CONTACT_EMAIL}`}
                className="text-sm text-primary hover:text-primary/80 transition-colors break-all"
              >
                {CONTACT_EMAIL}
              </a>
            </div>
          </div>

          <div className="flex items-start gap-3 p-4 rounded-lg bg-background/30 border border-primary/20 hover:border-primary/40 transition-colors">
            <Linkedin className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div className="flex-1">
              <p className="font-medium text-foreground">LinkedIn</p>
              <a 
                href="https://www.linkedin.com/in/anchal-kumar-verma-999858250/" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-sm text-primary hover:text-primary/80 transition-colors"
              >
                Anchal Kumar Verma
              </a>
            </div>
          </div>

          <div className="flex items-start gap-3 p-4 rounded-lg bg-background/30 border border-primary/20 hover:border-primary/40 transition-colors">
            <Github className="h-5 w-5 text-primary mt-0.5 shrink-0" />
            <div className="flex-1">
              <p className="font-medium text-foreground">GitHub</p>
              <a 
                href="https://github.com/AnchalSR" 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-sm text-primary hover:text-primary/80 transition-colors"
              >
                @AnchalSR
              </a>
            </div>
          </div>

          <div className="pt-4 border-t border-primary/20">
            <p className="text-sm text-muted-foreground">
              I typically respond within 24-48 hours. For urgent matters, please use email.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
