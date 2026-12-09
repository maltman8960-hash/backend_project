import ast
from pathlib import Path

path = Path("routes.py")
source = path.read_text(encoding="utf-8")
lines = source.splitlines(keepends=True)
tree = ast.parse(source)

# Find duplicate GET functions
nodes = [
    node for node in tree.body
    if isinstance(node, ast.FunctionDef)
    and node.name == "get_event"
]

if len(nodes) != 2:
    raise RuntimeError("Expected exactly two get_event functions")

if any(
    isinstance(node, ast.FunctionDef)
    and node.name == "delete_event"
    for node in tree.body
):
    raise RuntimeError("DELETE function already exists")

get_code = '''
@main_bp.route("/events/<int:event_id>", methods=["GET"])
@token_required
def get_event(event_id):

    event = db.session.get(Event, event_id)

    if event is None:
        return error_response(
            "not_found", "Event not found", 404
        )

    if event.user_id != g.current_user_id:
        return error_response(
            "forbidden", "You do not own this event", 403
        )

    return jsonify(event.to_dict()), 200

'''

delete_code = '''
@main_bp.route("/events/<int:event_id>", methods=["DELETE"])
@token_required
def delete_event(event_id):

    event = db.session.get(Event, event_id)

    if event is None:
        return error_response(
            "not_found", "Event not found", 404
        )

    if event.user_id != g.current_user_id:
        return error_response(
            "forbidden", "You do not own this event", 403
        )

    db.session.delete(event)
    db.session.commit()

    return "", 204

'''

# Replace the duplicate functions
for node, replacement in reversed(
    list(zip(nodes, [get_code, delete_code]))
):
    start = min(
        [node.lineno]
        + [d.lineno for d in node.decorator_list]
    ) - 1

    lines[start:node.end_lineno] = [replacement]

# Validate repaired code
result = "".join(lines)
compile(result, "routes.py", "exec")

# Back up original file
Path("routes_before_repair.py").write_text(
    source, encoding="utf-8"
)

# Save repaired routes
path.write_text(result, encoding="utf-8")

print("SUCCESS: GET and DELETE routes repaired.")
print("PATCH route was not modified.")
print("Ownership protection added.")