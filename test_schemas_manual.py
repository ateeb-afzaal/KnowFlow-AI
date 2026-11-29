from pydantic import ValidationError

from app.modules.workspaces.schemas import WorkspaceCreate, WorkspaceUpdate


def check(label, schema, data, should_pass):
    try:
        result = schema(**data)
        passed = should_pass
        print(f"{label}: {'PASS' if passed else 'FAIL'}")

        if passed:
            print("Result:", result.model_dump())

    except ValidationError:
        passed = not should_pass
        print(f"{label}: {'PASS' if passed else 'FAIL'}")


check("Valid creation", WorkspaceCreate, {"name": "AI Research"}, True)
check("Blank creation", WorkspaceCreate, {"name": "   "}, False)
check("Whitespace trimming", WorkspaceCreate, {"name": "  AI Research  "}, True)
check("Description update", WorkspaceUpdate, {"description": "Updated"}, True)
check("Blank name update", WorkspaceUpdate, {"name": "   "}, False)
check("Null name update", WorkspaceUpdate, {"name": None}, False)
check("Empty update", WorkspaceUpdate, {}, True)