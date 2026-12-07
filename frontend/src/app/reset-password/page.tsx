"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";

import { ResetPasswordForm } from "@/components/auth/auth-form";

function ResetPasswordContent() {
  const params = useSearchParams();
  return <ResetPasswordForm initialToken={params.get("token") ?? ""} />;
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<div className="grid min-h-[80vh] place-items-center text-sm text-muted-foreground">Loading reset form...</div>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
