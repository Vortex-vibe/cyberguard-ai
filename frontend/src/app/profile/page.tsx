"use client";
import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { KeyRound, Save, ShieldCheck, UserRound } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, PageHeader, btnPrimary, inputCls, labelCls, panelCls } from "@/components/ui";
import { api } from "@/services/api";
import { useAuth } from "@/hooks/useAuth";
import type { User } from "@/types";
import { formatDate } from "@/utils/format";

const nameSchema = z.object({ full_name: z.string().min(2, "Enter your full name") });
const passwordSchema = z.object({
  current_password: z.string().min(1, "Enter your current password"),
  new_password: z.string().min(8, "Use at least 8 characters"),
  confirm: z.string(),
}).refine((v) => v.new_password === v.confirm, { message: "Passwords do not match", path: ["confirm"] });

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [notice, setNotice] = useState<string | null>(null);
  const nameForm = useForm<z.infer<typeof nameSchema>>({ resolver: zodResolver(nameSchema) });
  const pwForm = useForm<z.infer<typeof passwordSchema>>({ resolver: zodResolver(passwordSchema) });

  useEffect(() => {
    if (user) nameForm.reset({ full_name: user.full_name });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.full_name]);

  const updateName = useMutation({
    mutationFn: (values: z.infer<typeof nameSchema>) =>
      api<User>("/auth/me", { method: "PATCH", body: { full_name: values.full_name } }),
    onSuccess: (u) => { setUser(u); setNotice("Profile updated."); },
    onError: (e) => setNotice(e instanceof Error ? e.message : "Update failed"),
  });
  const changePassword = useMutation({
    mutationFn: (values: z.infer<typeof passwordSchema>) =>
      api("/auth/change-password", { body: { current_password: values.current_password, new_password: values.new_password } }),
    onSuccess: () => { pwForm.reset(); setNotice("Password changed successfully."); },
    onError: (e) => setNotice(e instanceof Error ? e.message : "Password change failed"),
  });

  if (!user) return <Shell><p className="text-slate-400">Loading profile…</p></Shell>;

  return (
    <Shell>
      <PageHeader title="Profile" subtitle="Your account, role and credentials." />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}
      <div className="grid gap-5 lg:grid-cols-3">
        <section className={`${panelCls} h-fit text-center`}>
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-[#0E7C86] text-3xl font-extrabold text-white shadow-glow">
            {(user.full_name || user.email).slice(0, 1).toUpperCase()}
          </div>
          <h2 className="mt-4 text-xl font-extrabold text-white">{user.full_name}</h2>
          <p className="text-sm text-slate-500">{user.email}</p>
          <div className="mt-4 flex justify-center gap-2">
            <Badge><ShieldCheck className="h-3.5 w-3.5" /> {user.role}</Badge>
            <Badge className={user.is_active ? "border-emerald-400/30 bg-emerald-500/10 text-emerald-300" : "border-red-400/30 bg-red-500/10 text-red-300"}>
              {user.is_active ? "Active" : "Inactive"}
            </Badge>
          </div>
          <dl className="mt-6 space-y-2 text-left text-sm">
            <div className="flex justify-between border-b border-white/[0.05] pb-2"><dt className="text-slate-500">User ID</dt><dd className="text-slate-200">#{user.id}</dd></div>
            <div className="flex justify-between border-b border-white/[0.05] pb-2"><dt className="text-slate-500">Member since</dt><dd className="text-slate-200">{formatDate(user.created_at)}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Permissions</dt>
              <dd className="text-right text-slate-200">
                {user.role === "Administrator" ? "Full access incl. admin & retraining"
                  : user.role === "Analyst" ? "Analyse, investigate, update events"
                  : "Read-only exploration"}
              </dd></div>
          </dl>
        </section>

        <div className="space-y-5 lg:col-span-2">
          <section className={panelCls}>
            <h2 className="mb-4 flex items-center gap-2 font-bold text-white"><UserRound className="h-5 w-5 text-cyanx" /> Display name</h2>
            <form onSubmit={nameForm.handleSubmit((v) => updateName.mutate(v))} noValidate className="space-y-3">
              <div>
                <label className={labelCls} htmlFor="full-name">Full name</label>
                <input id="full-name" className={inputCls} autoComplete="name" {...nameForm.register("full_name")} />
                {nameForm.formState.errors.full_name && <p className="mt-1.5 text-xs text-red-300">{nameForm.formState.errors.full_name.message}</p>}
              </div>
              <div>
                <label className={labelCls} htmlFor="email-ro">Email (cannot be changed)</label>
                <input id="email-ro" className={inputCls} value={user.email} disabled readOnly />
              </div>
              <button type="submit" className={btnPrimary} disabled={updateName.isPending}>
                <Save className="h-4 w-4" /> {updateName.isPending ? "Saving…" : "Save name"}
              </button>
            </form>
          </section>

          <section className={panelCls}>
            <h2 className="mb-4 flex items-center gap-2 font-bold text-white"><KeyRound className="h-5 w-5 text-violetx" /> Change password</h2>
            <form onSubmit={pwForm.handleSubmit((v) => changePassword.mutate(v))} noValidate className="space-y-3">
              {([
                ["current_password", "Current password", "current-password"],
                ["new_password", "New password (min 8 characters)", "new-password"],
                ["confirm", "Confirm new password", "new-password"],
              ] as const).map(([name, label, auto]) => (
                <div key={name}>
                  <label className={labelCls} htmlFor={name}>{label}</label>
                  <input id={name} type="password" autoComplete={auto} className={inputCls} {...pwForm.register(name)} />
                  {pwForm.formState.errors[name] && <p className="mt-1.5 text-xs text-red-300">{pwForm.formState.errors[name]?.message}</p>}
                </div>
              ))}
              <button type="submit" className={btnPrimary} disabled={changePassword.isPending}>
                <KeyRound className="h-4 w-4" /> {changePassword.isPending ? "Changing…" : "Change password"}
              </button>
            </form>
          </section>
        </div>
      </div>
    </Shell>
  );
}
