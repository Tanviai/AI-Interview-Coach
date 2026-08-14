import React from 'react'
import { Briefcase, GraduationCap, Code, Globe, Mail, Phone, MapPin, List } from 'lucide-react'
import { ParsedResumeData } from '../../hooks/useResume'

interface ResumeSectionsProps {
  data: ParsedResumeData
}

export default function ResumeSections({ data }: ResumeSectionsProps) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Left side: Contact Info & Skills */}
      <div className="space-y-6">
        {/* Contact Info Card */}
        <div className="p-5 bg-card rounded-xl border border-border space-y-4">
          <h3 className="font-bold text-base border-b border-border pb-2 flex items-center gap-2">
            <Globe size={18} className="text-primary" />
            <span>Contact Details</span>
          </h3>
          <div className="space-y-3 text-sm">
            {data.name && (
              <div className="flex flex-col">
                <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Full Name</span>
                <span className="font-medium mt-0.5">{data.name}</span>
              </div>
            )}
            {data.email && (
              <div className="flex items-center gap-2.5 truncate">
                <Mail size={16} className="text-muted-foreground flex-shrink-0" />
                <span className="text-muted-foreground truncate hover:text-primary transition">{data.email}</span>
              </div>
            )}
            {data.phone && (
              <div className="flex items-center gap-2.5">
                <Phone size={16} className="text-muted-foreground flex-shrink-0" />
                <span className="text-muted-foreground">{data.phone}</span>
              </div>
            )}
            {data.location && (
              <div className="flex items-center gap-2.5">
                <MapPin size={16} className="text-muted-foreground flex-shrink-0" />
                <span className="text-muted-foreground">{data.location}</span>
              </div>
            )}
          </div>
          
          {data.links && data.links.length > 0 && (
            <div className="pt-2 border-t border-border space-y-2">
              <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider block">Links & Portfolios</span>
              <div className="flex flex-col gap-1.5 text-xs">
                {data.links.map((link, idx) => (
                  <a 
                    key={idx} 
                    href={link} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="text-primary hover:underline truncate"
                  >
                    {link.replace(/^https?:\/\/(www\.)?/, '')}
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Technical Skills Card */}
        <div className="p-5 bg-card rounded-xl border border-border space-y-4">
          <h3 className="font-bold text-base border-b border-border pb-2 flex items-center gap-2">
            <List size={18} className="text-primary" />
            <span>Technical Skills</span>
          </h3>
          <div className="flex flex-wrap gap-2">
            {data.technical_skills && data.technical_skills.length > 0 ? (
              data.technical_skills.map((skill, idx) => (
                <span 
                  key={idx} 
                  className="px-2.5 py-1 bg-primary/10 text-primary border border-primary/20 rounded-md text-xs font-medium"
                >
                  {skill}
                </span>
              ))
            ) : (
              <span className="text-sm text-muted-foreground italic">No skills detected.</span>
            )}
          </div>
        </div>
      </div>

      {/* Right side: Experience, Education, Projects */}
      <div className="lg:col-span-2 space-y-6">
        {/* Professional Summary */}
        {data.professional_summary && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-3">
            <h3 className="font-bold text-base border-b border-border pb-2">Professional Summary</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">{data.professional_summary}</p>
          </div>
        )}

        {/* Work Experience */}
        {data.work_experience && data.work_experience.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-4">
            <h3 className="font-bold text-base border-b border-border pb-2 flex items-center gap-2">
              <Briefcase size={18} className="text-primary" />
              <span>Work Experience</span>
            </h3>
            <div className="space-y-6">
              {data.work_experience.map((exp, idx) => (
                <div key={idx} className="relative pl-4 border-l-2 border-border space-y-1.5 last:pb-0">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
                    <h4 className="font-bold text-sm">{exp.role}</h4>
                    <span className="text-xs text-muted-foreground font-medium bg-muted px-2 py-0.5 rounded-md self-start sm:self-center">
                      {exp.duration}
                    </span>
                  </div>
                  <h5 className="text-xs text-primary font-semibold">{exp.company}</h5>
                  <p className="text-xs text-muted-foreground leading-relaxed whitespace-pre-line mt-1">
                    {exp.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Education */}
        {data.education && data.education.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-4">
            <h3 className="font-bold text-base border-b border-border pb-2 flex items-center gap-2">
              <GraduationCap size={18} className="text-primary" />
              <span>Education</span>
            </h3>
            <div className="space-y-4">
              {data.education.map((edu, idx) => (
                <div key={idx} className="flex justify-between items-start gap-4">
                  <div>
                    <h4 className="font-bold text-sm">{edu.institution}</h4>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {edu.degree} in {edu.major}
                    </p>
                  </div>
                  {edu.graduation_year && (
                    <span className="text-xs text-muted-foreground font-semibold bg-muted px-2 py-0.5 rounded-md">
                      Class of {edu.graduation_year}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Projects */}
        {data.projects && data.projects.length > 0 && (
          <div className="p-5 bg-card rounded-xl border border-border space-y-4">
            <h3 className="font-bold text-base border-b border-border pb-2 flex items-center gap-2">
              <Code size={18} className="text-primary" />
              <span>Projects</span>
            </h3>
            <div className="space-y-4">
              {data.projects.map((proj, idx) => (
                <div key={idx} className="space-y-1">
                  <h4 className="font-bold text-sm text-primary">{proj.title}</h4>
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    {proj.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
