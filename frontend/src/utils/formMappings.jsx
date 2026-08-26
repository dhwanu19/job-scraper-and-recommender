export const USER_TYPES = {
    'k12': 'K-12 Student',
    'uni': 'Undergraduate Student',
    'postgrad': 'Postgraduate Student',
    'research': 'Research Student',
    'career': 'Career Changer'
};

export const STUDY_FIELDS = {
    'computer_science': 'Computer Science',
    'engineering': 'Engineering',
    'business': 'Business & Management',
    'medicine': 'Medicine & Health Sciences',
    'natural_sciences': 'Natural Sciences',
    'social_sciences': 'Social Sciences',
    'humanities': 'Humanities',
    'arts': 'Arts & Design',
    'education': 'Education',
    'law': 'Law',
    'mathematics': 'Mathematics & Statistics'
};

export const CAREER_FIELDS = {
    'it': 'Information Technology',
    'software': 'Software Development',
    'healthcare': 'Healthcare',
    'finance': 'Finance & Banking',
    'retail': 'Retail & Sales',
    'education': 'Education',
    'engineering': 'Engineering',
    'manufacturing': 'Manufacturing',
    'hospitality': 'Hospitality & Tourism',
    'marketing': 'Marketing & Advertising',
    'construction': 'Construction',
    'government': 'Government & Public Service',
    'legal': 'Legal',
    'media': 'Media & Communications',
    'arts': 'Arts & Entertainment'
};

export const studyFieldOptions = Object.entries(STUDY_FIELDS).map(([value, label]) => ({ value, label }));
studyFieldOptions.push({ value: "other", label: "Other" });

export const careerFieldOptions = Object.entries(CAREER_FIELDS).map(([value, label]) => ({ value, label }));
careerFieldOptions.push({ value: "other", label: "Other" });
