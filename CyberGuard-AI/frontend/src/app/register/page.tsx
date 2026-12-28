"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, ShieldCheck, UserPlus } from "lucide-react";
import AuthLayout from "@/features/AuthLayout";
import { btnPrimary, inputCls, labelCls } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";

const schema = z.object({
  full_name: z.string().min(2, "Enter your full name"),
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Use at least 8 characters"),
  confirm: z.string(),
}).refine((v) => v.password === v.confirm, { message: "Passwords do not match", path: ["confirm"] });
type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (values: FormValues) => {
    setError(null);
    try {
      await registerUser(values.email, values.password, values.full_name);
      router.replace("/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Registration failed. Please try again.");
    }
  };

  const field = (name: keyof FormValues, label: string, type: string, autoComplete: string, placeholder: string) => (
    <div>
      <label htmlFor={name} className={labelCls}>{label}</label>
      <input id={name} type={type} autoComplete={autoComplete} placeholder={placeholder} className={inputCls} {...register(name)} />
      {errors[name] && <p className="mt-1.5 text-xs text-red-300">{errors[name]?.message}</p>}
    </div>
  );

  return (
    <AuthLayout title="Create your account" subtitle="Start analysing network traffic with four detection engines."
      footer={<>Already registered? <Link href="/login" className="font-semibold text-cyanx hover:text-white">Sign in</Link></>}>
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
        {error && <div role="alert" className="rounded-xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div>}
        {field("full_name", "Full name", "text", "name", "Ada Lovelace")}
        {field("email", "Email", "email", "email", "you@company.com")}
        {field("password", "Password", "password", "new-password", "At least 8 characters")}
        {field("confirm", "Confirm password", "password", "new-password", "Repeat your password")}
        <button type="submit" disabled={isSubmitting} className={`${btnPrimary} w-full py-3`}>
          {isSubmitting ? <Loader2 className="h-5 w-5 animate-spin" /> : <UserPlus className="h-5 w-5" />}
          {isSubmitting ? "Creating account…" : "Create account"}
        </button>
        <p className="flex items-start gap-2 text-xs text-slate-500">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-cyanx" />
          New accounts start with the Viewer role. An administrator can promote you to Analyst or Administrator.
        </p>
      </form>
    </AuthLayout>
  );
}
