#!/bin/bash

JUNIT_REPORT_FILE=${JUNIT_REPORT_FILE:-_out/artifacts/junit.functest.xml}

BASE_LABEL_EXCLUDES='!(single-replica)&&(!QUARANTINE)&&(!requireHugepages2Mi)&&(!requireHugepages1Gi)&&(!SwapTest)'

# Build the static label filter (excludes + flake suppression); test focusing handled via KUBEVIRT_E2E_FOCUS env.
build_label_filter() {
    echo "--label-filter=(!flake-check)&&(${TEST_FOCUS}&&${BASE_LABEL_EXCLUDES})"
}

# Extract failing test names from JUnit file and decode common XML/HTML entities.
extract_failures() {
    local file="$1"
    [[ -s ${file} ]] || return 0
    # Each record ends at </testcase>; if the record contains <failure or <error we treat it as failed.
    awk -v RS='</testcase>' 'index($0,"<failure")||index($0,"<error") { if (match($0,/name=\"([^\"]+)\"/,a)) print a[1] }' "${file}" |
        sed '/^$/d' |
        perl -pe 's/&quot;/"/g; s/&#39;/'"'"'/g; s/&apos;/'"'"'/g; s/&lt;/</g; s/&gt;/>/g; s/&amp;/&/g'
}

escape_regex() {
    # Use Perl to escape all regex metacharacters so test names become literal patterns.
    # Characters escaped: \ [ ] ( ) { } . ^ $ | * + ?
    perl -pe 's/([\\\[\]\(\)\{\}\.\^\$\|\*\+\?])/\\$1/g'
}

# Parse failures
mapfile -t failed_tests < <(extract_failures "${JUNIT_REPORT_FILE}")
if [[ ${#failed_tests[@]} -eq 0 ]]; then
    echo "No failing tests detected after attempt ${run_number}. Stopping early."
    overall_status=0
    break
elif [[ ${#failed_tests[@]} -eq 1 && ${failed_tests[0]} =~ 'Tests Suite'$ ]]; then
    echo "Suite-level failure detected. Stopping early."
    overall_status=0
    break
fi

echo "Failing tests (${#failed_tests[@]}):"
for t in "${failed_tests[@]}"; do
    echo "  - $t"
done

# Derive new LABEL_FILTER from failing test names (regex OR group)
# Normalize (dedupe) after decoding to avoid redundant alternations.
escaped_joined=$(printf '%s\n' "${failed_tests[@]}" | sort -u | escape_regex | paste -sd '|' -)
LABEL_FILTER="(${escaped_joined})"
export LABEL_FILTER
echo "Updated LABEL_FILTER for next attempt to: ${LABEL_FILTER}"
