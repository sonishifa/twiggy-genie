import type { Metadata } from "next";
import { Suspense } from "react";
import { GroupOrder } from "@/components/group/GroupOrder";

export const metadata: Metadata = { title: "Group order" };

export default function GroupPage({ params }: PageProps<"/g/[code]">) {
  return (
    <Suspense fallback={<p>Loading…</p>}>
      <GroupFromLink params={params} />
    </Suspense>
  );
}

async function GroupFromLink({
  params,
}: Pick<PageProps<"/g/[code]">, "params">) {
  const { code } = await params;
  return <GroupOrder code={code} />;
}
