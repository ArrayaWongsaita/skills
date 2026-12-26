import Form from "next/form";
import { Button } from "#shared/ui/button";
import { Input } from "#shared/ui/input";
import { NativeSelect, NativeSelectOption } from "#shared/ui/native-select";
import { KINDS } from "./equipment.labels";

export function EquipmentSearch({ words, kind }: { words: string; kind: string }) {
  return (
    <Form action="/equipment" className="flex gap-2">
      <Input name="words" defaultValue={words} aria-label="Search by name" placeholder="Search by name" className="max-w-60" />
      <NativeSelect name="kind" defaultValue={kind} aria-label="Kind">
        <NativeSelectOption value="">All kinds</NativeSelectOption>
        {Object.entries(KINDS).map(([value, label]) => (
          <NativeSelectOption key={value} value={value}>
            {label}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      <Button type="submit" variant="outline">
        Search
      </Button>
    </Form>
  );
}
