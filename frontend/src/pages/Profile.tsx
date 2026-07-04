import { useState, useRef, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { UploadResumeResult } from '../api/client';
import { Upload, User, Plus, X, Loader2, Check, Briefcase, GraduationCap, FolderGit2, Sparkles, AlertCircle } from 'lucide-react';

interface ProfileData {
  name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  target_roles: string[];
  target_locations: string[];
  summary: string;
  skills: string[];
  experience: { company: string; title: string; start: string; end: string; bullets: string[] }[];
  education: { school: string; degree: string; year: string }[];
  projects: { name: string; description: string; link: string }[];
  resume_text: string;
  has_resume_file: boolean;
}

const emptyProfile: ProfileData = {
  name: '', email: '', phone: '', location: '', linkedin: '', github: '',
  target_roles: [], target_locations: [], summary: '', skills: [],
  experience: [], education: [], projects: [], resume_text: '', has_resume_file: false,
};

export function ProfilePage() {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState('');
  const [saveMsg, setSaveMsg] = useState('');
  const [uploadResult, setUploadResult] = useState<UploadResumeResult | null>(null);
  const [tagInput, setTagInput] = useState('');
  const [tagField, setTagField] = useState<'skills' | 'target_roles' | 'target_locations' | null>(null);

  const { data: profile, isLoading, isError } = useQuery({
    queryKey: ['profile'],
    queryFn: async () => {
      try {
        return await api.getProfile();
      } catch (err: any) {
        if (err.message?.includes('404')) {
          return await api.initProfile();
        }
        throw err;
      }
    },
    retry: 1,
  });

  const [form, setForm] = useState<ProfileData>(emptyProfile);
  const [loaded, setLoaded] = useState(false);
  const [parseBanner, setParseBanner] = useState('');

  useEffect(() => {
    if (profile && !loaded) {
      setForm({ ...emptyProfile, ...profile });
      setLoaded(true);
      if (profile.resume_text && profile.name) {
        setParseBanner('Resume was parsed and profile auto-filled. Review your data below.');
        setTimeout(() => setParseBanner(''), 5000);
      }
    }
  }, [profile, loaded]);

  const saveMutation = useMutation({
    mutationFn: () => api.updateProfile(form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      setSaveMsg('Profile saved!');
      setTimeout(() => setSaveMsg(''), 2000);
    },
  });

  const acceptParsed = () => {
    if (!uploadResult?.parsed) return;
    const p = uploadResult.parsed;
    setForm(f => ({
      ...f,
      resume_text: uploadResult.resume_text,
      name: p.name || f.name,
      email: p.email || f.email,
      phone: p.phone || f.phone,
      location: p.location || f.location,
      linkedin: p.linkedin || f.linkedin,
      github: p.github || f.github,
      summary: p.summary || f.summary,
      skills: p.skills?.length > 0 ? p.skills : f.skills,
      target_roles: p.target_roles?.length > 0 ? p.target_roles : f.target_roles,
      target_locations: p.target_locations?.length > 0 ? p.target_locations : f.target_locations,
      experience: p.experience?.length > 0 ? p.experience : f.experience,
      education: p.education?.length > 0 ? p.education : f.education,
      projects: p.projects?.length > 0 ? p.projects : f.projects,
    }));
    setUploadResult(null);
    setUploadMsg('Parsed data applied! Review and save.');
    setTimeout(() => setUploadMsg(''), 3000);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadMsg('');
    setUploadResult(null);
    try {
      const result = await api.uploadResume(file);
      setUploadResult(result);
      setForm(f => ({ ...f, resume_text: result.resume_text }));
      setUploadMsg(result.message);
      queryClient.invalidateQueries({ queryKey: ['profile'] });
    } catch (err: any) {
      setUploadMsg(`Error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const addTag = () => {
    if (!tagInput.trim() || !tagField) return;
    setForm(f => ({ ...f, [tagField]: [...f[tagField], tagInput.trim()] }));
    setTagInput('');
  };

  const removeTag = (field: 'skills' | 'target_roles' | 'target_locations', idx: number) => {
    setForm(f => ({ ...f, [field]: f[field].filter((_, i) => i !== idx) }));
  };

  const addExperience = () => {
    setForm(f => ({ ...f, experience: [...f.experience, { company: '', title: '', start: '', end: '', bullets: [''] }] }));
  };

  const updateExperience = (idx: number, field: string, value: string) => {
    setForm(f => { const exp = [...f.experience]; (exp[idx] as any)[field] = value; return { ...f, experience: exp }; });
  };

  const updateBullet = (expIdx: number, bulletIdx: number, value: string) => {
    setForm(f => { const exp = [...f.experience]; exp[expIdx].bullets[bulletIdx] = value; return { ...f, experience: exp }; });
  };

  const addBullet = (expIdx: number) => {
    setForm(f => { const exp = [...f.experience]; exp[expIdx].bullets.push(''); return { ...f, experience: exp }; });
  };

  const removeBullet = (expIdx: number, bulletIdx: number) => {
    setForm(f => {
      const exp = [...f.experience];
      exp[expIdx] = { ...exp[expIdx], bullets: exp[expIdx].bullets.filter((_, i) => i !== bulletIdx) };
      return { ...f, experience: exp };
    });
  };

  const removeExperience = (idx: number) => {
    setForm(f => ({ ...f, experience: f.experience.filter((_, i) => i !== idx) }));
  };

  const addEducation = () => {
    setForm(f => ({ ...f, education: [...f.education, { school: '', degree: '', year: '' }] }));
  };

  const updateEducation = (idx: number, field: string, value: string) => {
    setForm(f => { const edu = [...f.education]; (edu[idx] as any)[field] = value; return { ...f, education: edu }; });
  };

  const removeEducation = (idx: number) => {
    setForm(f => ({ ...f, education: f.education.filter((_, i) => i !== idx) }));
  };

  const addProject = () => {
    setForm(f => ({ ...f, projects: [...f.projects, { name: '', description: '', link: '' }] }));
  };

  const updateProject = (idx: number, field: string, value: string) => {
    setForm(f => { const proj = [...f.projects]; (proj[idx] as any)[field] = value; return { ...f, projects: proj }; });
  };

  const removeProject = (idx: number) => {
    setForm(f => ({ ...f, projects: f.projects.filter((_, i) => i !== idx) }));
  };

  if (isLoading) {
    return <div className="flex justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-blue-600" /></div>;
  }

  if (isError) {
    return (
      <div className="max-w-3xl">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Profile</h1>
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center gap-3 text-red-600">
            <AlertCircle className="w-5 h-5" />
            <p className="text-sm">Could not load profile. Make sure the backend server is running on port 8000.</p>
          </div>
          <button
            onClick={() => { setLoaded(false); window.location.reload(); }}
            className="mt-4 px-4 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded-lg"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Profile</h1>
      <p className="text-gray-500 mb-8">Upload your resume and we'll auto-extract your skills, experience, and more.</p>

      {parseBanner && (
        <div className="bg-green-50 border border-green-200 rounded-lg px-4 py-3 mb-6 flex items-center gap-2">
          <Check className="w-4 h-4 text-green-600" />
          <p className="text-sm text-green-700">{parseBanner}</p>
        </div>
      )}

      {/* === Resume Upload === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <Upload className="w-5 h-5 text-blue-600" /> Resume Upload
        </h2>
        <div className="flex items-center gap-4 mb-4">
          <input ref={fileInputRef} type="file" accept=".pdf,.docx" onChange={handleUpload} className="hidden" />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50"
          >
            {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
            {form.has_resume_file ? 'Replace Resume' : 'Upload Resume (PDF or DOCX)'}
          </button>
          {form.has_resume_file && (
            <span className="flex items-center gap-1 text-sm text-green-600">
              <Check className="w-4 h-4" /> Resume on file
            </span>
          )}
        </div>
        {uploading && <p className="text-sm text-blue-600 flex items-center gap-2"><Loader2 className="w-3 h-3 animate-spin" /> AI-parsing your resume...</p>}
        {uploadMsg && <p className={`text-sm mt-2 ${uploadMsg.startsWith('Error') ? 'text-red-600' : 'text-green-600'}`}>{uploadMsg}</p>}
      </div>

      {/* === Parsed Data Preview === */}
      {uploadResult?.parsed && (
        <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-xl p-6 shadow-sm border border-blue-100 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-blue-600" />
              <h2 className="text-lg font-semibold text-gray-900">AI-Extracted Data</h2>
            </div>
            <span className="text-xs text-blue-600 bg-blue-100 px-2 py-1 rounded">
              {uploadResult.fields_filled.length} fields found
            </span>
          </div>
          <p className="text-sm text-gray-600 mb-4">
            We extracted this from your resume. Click <strong>"Apply to Profile"</strong> to use it, or edit manually below.
          </p>

          <div className="grid grid-cols-2 gap-3 mb-4">
            {[
              { label: 'Name', value: uploadResult.parsed.name },
              { label: 'Email', value: uploadResult.parsed.email },
              { label: 'Phone', value: uploadResult.parsed.phone },
              { label: 'Location', value: uploadResult.parsed.location },
              { label: 'LinkedIn', value: uploadResult.parsed.linkedin },
              { label: 'GitHub', value: uploadResult.parsed.github },
            ].map(({ label, value }) => value ? (
              <div key={label} className="text-sm">
                <span className="font-medium text-gray-500">{label}: </span>
                <span className="text-gray-900">{value}</span>
              </div>
            ) : null)}
          </div>

          {uploadResult.parsed.summary && (
            <div className="text-sm mb-3">
              <span className="font-medium text-gray-500">Summary: </span>
              <span className="text-gray-700">{uploadResult.parsed.summary}</span>
            </div>
          )}

          <div className="flex flex-wrap gap-1 mb-3">
            {uploadResult.parsed.skills.map((s, i) => (
              <span key={i} className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-xs font-medium">{s}</span>
            ))}
          </div>

          {uploadResult.parsed.experience.length > 0 && (
            <div className="text-xs text-gray-500 mb-4">
              {uploadResult.parsed.experience.length} experience entries, {uploadResult.parsed.education.length} education entries extracted
            </div>
          )}

          <button
            onClick={acceptParsed}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700"
          >
            <Check className="w-4 h-4" /> Apply to Profile
          </button>
        </div>
      )}

      {/* === Personal Info === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <User className="w-5 h-5 text-blue-600" /> Personal Information
        </h2>
        <div className="grid grid-cols-2 gap-4">
          {[
            { key: 'name', label: 'Full Name', placeholder: 'John Doe' },
            { key: 'email', label: 'Email', placeholder: 'john@example.com' },
            { key: 'phone', label: 'Phone', placeholder: '+1-555-0123' },
            { key: 'location', label: 'Location', placeholder: 'San Francisco, CA' },
            { key: 'linkedin', label: 'LinkedIn', placeholder: 'https://linkedin.com/in/...' },
            { key: 'github', label: 'GitHub', placeholder: 'https://github.com/...' },
          ].map(({ key, label, placeholder }) => (
            <div key={key}>
              <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
              <input type="text" value={(form as any)[key] || ''}
                onChange={(e) => setForm(f => ({ ...f, [key]: e.target.value }))}
                placeholder={placeholder}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
            </div>
          ))}
        </div>
      </div>

      {/* === Summary === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Summary</h2>
        <textarea value={form.summary} onChange={(e) => setForm(f => ({ ...f, summary: e.target.value }))}
          rows={3} placeholder="A brief summary about yourself..."
          className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm" />
      </div>

      {/* === Tag Sections === */}
      {([
        { key: 'target_roles' as const, label: 'Target Roles', placeholder: 'e.g. Software Engineer' },
        { key: 'skills' as const, label: 'Skills', placeholder: 'e.g. Python' },
        { key: 'target_locations' as const, label: 'Target Locations', placeholder: 'e.g. Remote' },
      ]).map(({ key, label, placeholder }) => (
        <div key={key} className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">{label}</h2>
          <div className="flex flex-wrap gap-2 mb-3">
            {form[key].map((tag, idx) => (
              <span key={idx} className="flex items-center gap-1 px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs font-medium">
                {tag}
                <button onClick={() => removeTag(key, idx)} className="hover:text-red-500"><X className="w-3 h-3" /></button>
              </span>
            ))}
          </div>
          <div className="flex gap-2">
            <input type="text" value={tagField === key ? tagInput : ''}
              onChange={(e) => { setTagField(key); setTagInput(e.target.value); }}
              onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addTag(); }}}
              placeholder={placeholder}
              className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
            <button onClick={addTag} className="px-3 py-2 bg-gray-100 rounded-lg text-sm hover:bg-gray-200">
              <Plus className="w-4 h-4" />
            </button>
          </div>
        </div>
      ))}

      {/* === Experience === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Briefcase className="w-5 h-5 text-blue-600" /> Experience
          </h2>
          <button onClick={addExperience} className="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded">
            <Plus className="w-4 h-4" /> Add
          </button>
        </div>
        <div className="space-y-4">
          {form.experience.map((exp, idx) => (
            <div key={idx} className="border border-gray-200 rounded-lg p-4 relative">
              <button onClick={() => removeExperience(idx)}
                className="absolute top-2 right-2 text-gray-400 hover:text-red-500">
                <X className="w-4 h-4" />
              </button>
              <div className="grid grid-cols-2 gap-3 mb-3">
                <input type="text" value={exp.company} onChange={(e) => updateExperience(idx, 'company', e.target.value)}
                  placeholder="Company" className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
                <input type="text" value={exp.title} onChange={(e) => updateExperience(idx, 'title', e.target.value)}
                  placeholder="Title" className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
                <input type="text" value={exp.start} onChange={(e) => updateExperience(idx, 'start', e.target.value)}
                  placeholder="Start (e.g. 2023-01)" className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
                <input type="text" value={exp.end} onChange={(e) => updateExperience(idx, 'end', e.target.value)}
                  placeholder="End (e.g. Present)" className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              </div>
              <div className="space-y-2">
                {exp.bullets.map((bullet, bIdx) => (
                  <div key={bIdx} className="flex gap-2">
                    <input type="text" value={bullet} onChange={(e) => updateBullet(idx, bIdx, e.target.value)}
                      placeholder="Bullet point..." className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
                    <button onClick={() => removeBullet(idx, bIdx)} className="text-gray-400 hover:text-red-500">
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
                <button onClick={() => addBullet(idx)} className="text-xs text-blue-600 hover:text-blue-800">+ Add bullet</button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* === Education === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <GraduationCap className="w-5 h-5 text-blue-600" /> Education
          </h2>
          <button onClick={addEducation} className="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded">
            <Plus className="w-4 h-4" /> Add
          </button>
        </div>
        <div className="space-y-3">
          {form.education.map((edu, idx) => (
            <div key={idx} className="flex gap-3 items-center">
              <input type="text" value={edu.school} onChange={(e) => updateEducation(idx, 'school', e.target.value)}
                placeholder="School" className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" value={edu.degree} onChange={(e) => updateEducation(idx, 'degree', e.target.value)}
                placeholder="Degree" className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" value={edu.year} onChange={(e) => updateEducation(idx, 'year', e.target.value)}
                placeholder="Year" className="w-24 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <button onClick={() => removeEducation(idx)} className="text-gray-400 hover:text-red-500">
                <X className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* === Projects === */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <FolderGit2 className="w-5 h-5 text-blue-600" /> Projects
          </h2>
          <button onClick={addProject} className="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:bg-blue-50 rounded">
            <Plus className="w-4 h-4" /> Add
          </button>
        </div>
        <div className="space-y-3">
          {form.projects.map((proj, idx) => (
            <div key={idx} className="flex gap-3 items-center">
              <input type="text" value={proj.name} onChange={(e) => updateProject(idx, 'name', e.target.value)}
                placeholder="Project name" className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" value={proj.description} onChange={(e) => updateProject(idx, 'description', e.target.value)}
                placeholder="Description" className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <input type="text" value={proj.link} onChange={(e) => updateProject(idx, 'link', e.target.value)}
                placeholder="Link" className="w-40 px-3 py-2 border border-gray-300 rounded-lg text-sm" />
              <button onClick={() => removeProject(idx)} className="text-gray-400 hover:text-red-500">
                <X className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* === Save === */}
      <button
        onClick={() => saveMutation.mutate()}
        disabled={saveMutation.isPending}
        className="flex items-center gap-2 px-6 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 disabled:opacity-50 mb-8"
      >
        {saveMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
        {saveMutation.isPending ? 'Saving...' : 'Save Profile'}
      </button>
      {saveMsg && (
        <span className="ml-3 text-sm text-green-600">{saveMsg}</span>
      )}
    </div>
  );
}
