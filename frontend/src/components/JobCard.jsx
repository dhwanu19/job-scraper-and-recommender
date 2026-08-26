import React from 'react';
import { Building, MapPin, Calendar, Tag, CircleDollarSign, Briefcase } from "lucide-react";

// This component is responsible for rendering a job card
export default function JobCard({ job, onTellMeMore }) {
  return (
    <div
      className="group relative bg-white border p-4 rounded-md shadow-sm hover:shadow-md transition-shadow cursor-pointer"
      onClick={() => window.open(job.url, '_blank')}
    >
      <button
        onClick={(e) => {
          e.stopPropagation(); 
          onTellMeMore(job);   
        }}
        className="absolute bottom-2 right-2 w-40 h-10px-2 py-1 bg-blue-500 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity"
      >
        Tell me more
      </button>

      <div className="flex justify-between items-start">
        <div className="text-left">
          <div className="flex items-center gap-2 font-medium text-lg">
            {job.title}
          </div>
          <div className="flex items-center gap-2 text-gray-600 mt-1">
            <Building size={16} className="text-gray-500" />
            {job.company}
          </div>
          <div className="flex items-center gap-2 text-gray-600 mt-1">
            <MapPin size={16} className="text-gray-500" />
            {job.location}
          </div>
        </div>
        <div className="flex items-center font-medium">
          {job.match}
        </div>
      </div>

      {/* job metadata */}
      <div className="flex flex-wrap gap-4 mt-4 text-gray-700 pt-3 border-t border-gray-100">
        {job.salary && (
          <div className="flex items-center text-sm">
            <CircleDollarSign size={14} className="mr-1 text-gray-500" />
            <span>{job.salary}</span>
          </div>
        )}
        {job.experience && (
          <div className="flex items-center text-sm">
            <Briefcase size={14} className="mr-1 text-gray-500" />
            <span>{job.experience}</span>
          </div>
        )}
        {job.postedDate && (
          <div className="flex items-center text-sm">
            <Calendar size={14} className="mr-1 text-gray-500" />
            <span>Posted {job.postedDate}</span>
          </div>
        )}
        {job.field && (
          <div className="flex items-center text-sm">
            <Tag size={14} className="mr-1" />
            <span>{job.field}</span>
          </div>
        )}
      </div>

      {/* skills */}
      <div className="text-left mt-3 flex flex-wrap gap-2">
        {job.skills && job.skills.map((skill, idx) => (
          <span
            key={idx}
            className="inline-flex items-center bg-gray-200 text-gray-700 px-2 py-1 rounded text-sm"
          >
            {skill}
          </span>
        ))}
      </div>
    </div>
  );
}
