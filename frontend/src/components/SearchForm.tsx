import { useId, useState, type FormEvent } from "react";
import { parseRepository, repositoryPath } from "../lib/repository";
import { navigate } from "../lib/router";

/** The repository search. `large` is the version on the landing page. */
export function SearchForm({ large = false }: { large?: boolean }) {
  const id = useId();
  const [value, setValue] = useState("");
  const [invalid, setInvalid] = useState(false);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const repository = parseRepository(value);
    setInvalid(repository === null);
    if (repository) {
      setValue("");
      navigate(repositoryPath(repository));
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="relative w-full" role="search">
      <label htmlFor={id} className={large ? "mb-2 block font-medium" : "sr-only"}>
        GitHub repository
      </label>
      <div className="flex gap-2">
        <input
          id={id}
          value={value}
          onChange={(event) => {
            setValue(event.target.value);
            setInvalid(false);
          }}
          placeholder={large ? "https://github.com/owner/repository" : "owner/repository"}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          aria-invalid={invalid}
          aria-describedby={invalid ? `${id}-error` : undefined}
          className={`min-w-0 flex-1 rounded border bg-page px-3 placeholder:text-muted ${
            invalid ? "border-bad" : "border-line-strong"
          } ${large ? "h-12 text-lg" : "h-9 text-sm"}`}
        />
        <button
          type="submit"
          className={`rounded bg-accent font-medium text-on-accent hover:bg-accent-strong ${
            large ? "h-12 px-6 text-lg" : "h-9 px-3 text-sm"
          }`}
        >
          Analyse
        </button>
      </div>
      {invalid && (
        <p
          id={`${id}-error`}
          role="alert"
          className={`text-sm text-bad ${
            large
              ? "mt-2"
              : "absolute top-full right-0 left-0 z-10 mt-1 rounded border border-bad bg-page p-2"
          }`}
        >
          Enter a repository address, such as https://github.com/owner/repository.
        </p>
      )}
    </form>
  );
}
