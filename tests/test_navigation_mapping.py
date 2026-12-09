"""Regression tests for the WINPULSE sidebar-to-renderer navigation contract."""
import ast
import pathlib
import unittest


APP_PATH = pathlib.Path(__file__).resolve().parent.parent / "winpulse" / "app_main.py"


class NavigationMappingTests(unittest.TestCase):
    def test_every_sidebar_item_targets_an_existing_renderer(self):
        tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
        menu_sections = None
        renderer_sections = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if any(isinstance(target, ast.Name) and target.id == "sections" for target in node.targets):
                    menu_sections = ast.literal_eval(node.value)
            if (isinstance(node, ast.Compare) and isinstance(node.left, ast.Name)
                    and node.left.id == "section"):
                for comparator in node.comparators:
                    if isinstance(comparator, ast.Constant) and isinstance(comparator.value, str):
                        renderer_sections.add(comparator.value)
                    elif isinstance(comparator, (ast.Tuple, ast.List, ast.Set)):
                        renderer_sections.update(
                            item.value for item in comparator.elts
                            if isinstance(item, ast.Constant) and isinstance(item.value, str)
                        )

        self.assertIsNotNone(menu_sections, "sections assignment not found")
        menu_targets = set(menu_sections)
        self.assertEqual(
            menu_targets,
            renderer_sections,
            "Every sidebar item must match a section renderer; "
            f"missing renderers={sorted(menu_targets - renderer_sections)}, "
            f"unreachable renderers={sorted(renderer_sections - menu_targets)}",
        )


if __name__ == "__main__":
    unittest.main()
