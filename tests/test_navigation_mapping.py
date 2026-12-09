"""Regression tests for the WINPULSE sidebar-to-renderer navigation contract."""
import ast
import pathlib
import unittest


APP_PATH = pathlib.Path(__file__).resolve().parent.parent / "app.py"


class NavigationMappingTests(unittest.TestCase):
    def test_every_sidebar_item_targets_an_existing_renderer(self):
        tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
        section_groups = None
        renderer_sections = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if any(isinstance(target, ast.Name) and target.id == "section_groups" for target in node.targets):
                    section_groups = ast.literal_eval(node.value)
            if isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == "selected_section":
                for comparator in node.comparators:
                    if isinstance(comparator, ast.Constant) and isinstance(comparator.value, str):
                        renderer_sections.add(comparator.value)

        self.assertIsNotNone(section_groups, "section_groups assignment not found")
        menu_targets = {
            item[1]
            for _group_title, _widget_key, items in section_groups
            for item in items
        }
        self.assertEqual(
            menu_targets,
            renderer_sections,
            "Every sidebar target must match exactly one selected_section renderer; "
            f"missing renderers={sorted(menu_targets - renderer_sections)}, "
            f"unreachable renderers={sorted(renderer_sections - menu_targets)}",
        )


if __name__ == "__main__":
    unittest.main()
