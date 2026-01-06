import os
import shutil
from abc import ABC, abstractmethod
from typing import List


# =========================
# Interfaces (abstractions)
# =========================

class IFileExplorer(ABC):
    @property
    @abstractmethod
    def current_path(self) -> str:
        pass

    @current_path.setter
    @abstractmethod
    def current_path(self, value: str) -> None:
        pass

    @abstractmethod
    def display_directory_contents(self) -> None:
        pass

    @abstractmethod
    def navigate(self, index: int) -> None:
        pass

    @abstractmethod
    def go_to_parent_directory(self) -> None:
        pass

class IFileOps(ABC):
    """Small interface: only what FileManager needs (ISP)."""
    @abstractmethod
    def exists(self, path: str) -> bool:
        pass

    @abstractmethod
    def is_file(self, path: str) -> bool:
        pass
    @abstractmethod
    def is_dir(self, path: str) -> bool:
        pass

    @abstractmethod
    def remove_file(self, path: str) -> None:
        pass

    @abstractmethod
    def remove_dir_tree(self, path: str) -> None:
        pass

    @abstractmethod
    def copy2(self, src: str, dst_dir: str) -> None:
        pass

    @abstractmethod
    def move(self, src: str, dst_dir: str) -> None:
        pass


class IUserIO(ABC):
    """Abstraction for UI (console, GUI, tests)."""
    @abstractmethod
    def write(self, message: str) -> None:
        pass

    @abstractmethod
    def read(self, prompt: str) -> str:
        pass

# =========================
# Existing class (unchanged)
# =========================

class FileSelector:
    def __init__(self):
        self.selected_files = []
        self.current_directory_contents = []

    def load_directory_contents(self, directory_path):
        try:
            self.current_directory_contents = os.listdir(directory_path)
            return self.current_directory_contents
        except Exception as e:
            print(f"Error loading directory contents: {e}")
            return []

    def select_files_by_indices(self, indices, directory_path):
        try:
            selected_indices = [int(i.strip()) for i in indices.split(',')]
            self.selected_files.clear()

            for index in selected_indices:
                if 0 <= index < len(self.current_directory_contents):
                    full_path = os.path.join(directory_path, self.current_directory_contents[index])
                    self.selected_files.append(full_path)

            print("Selected files:")
            for file in self.selected_files:
                print(f" - {os.path.basename(file)}")

            return self.selected_files
        except ValueError:
            print("Invalid input. Please enter valid indices.")
            return []
        except Exception as e:
            print(f"Error selecting files: {e}")
            return []

    def get_selected_files(self):
        return self.selected_files

    def clear_selection(self):
        self.selected_files.clear()


# =========================
# Concrete implementations
# =========================

class ConsoleIO(IUserIO):
    def write(self, message: str) -> None:
        print(message)

    def read(self, prompt: str) -> str:
        return input(prompt)


class LocalFileOps(IFileOps):
    def exists(self, path: str) -> bool:
        return os.path.exists(path)

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def is_dir(self, path: str) -> bool:
        return os.path.isdir(path)

    def remove_file(self, path: str) -> None:
        os.remove(path)

    def remove_dir_tree(self, path: str) -> None:
        shutil.rmtree(path)

    def copy2(self, src: str, dst_dir: str) -> None:
        shutil.copy2(src, dst_dir)

    def move(self, src: str, dst_dir: str) -> None:
        shutil.move(src, dst_dir)


class FileExplorer(IFileExplorer):
    """Same responsibilities as Step 1; now behind an interface."""
    def __init__(self, file_selector: FileSelector, start_path: str | None = None):
        self._current_path = start_path or os.path.expanduser('~')
        self._file_selector = file_selector

    @property
    def current_path(self) -> str:
        return self._current_path

    @current_path.setter
    def current_path(self, value: str) -> None:
        self._current_path = value

    def display_directory_contents(self) -> None:
        try:
            contents = self._file_selector.load_directory_contents(self._current_path)
            print(f"\nCurrent Directory: {self._current_path}")
            print("-" * 50)
            for index, element in enumerate(contents):
                full_path = os.path.join(self._current_path, element)
                element_type = "📁 Folder" if os.path.isdir(full_path) else "📄 File"
                print(f"{index}. {element_type}: {element}")
        except PermissionError:
            print("Access denied to this directory.")
        except Exception as e:
            print(f"Error: {e}")

    def navigate(self, index: int) -> None:
        try:
            contents = os.listdir(self._current_path)
            selected_element = contents[index]
            full_path = os.path.join(self._current_path, selected_element)

            if os.path.isdir(full_path):
                self._current_path = full_path
                self.display_directory_contents()
            else:
                print(f"Cannot open file {selected_element}")
        except Exception as e:
            print(f"Navigation error: {e}")

    def go_to_parent_directory(self) -> None:
        self._current_path = os.path.dirname(self._current_path)
        self.display_directory_contents()


# =========================
# FileManager with IoC / DI
# =========================

class FileManager:
    """
    This is the class under heavy evolution -> make it testable:
    - depends only on abstractions (DIP)
    - small interfaces (ISP)
    - new explorers / io / fileops can be plugged without changing FileManager (OCP)
    """
    def __init__(
        self,
        explorer: IFileExplorer,
        file_selector: FileSelector,
        file_ops: IFileOps,
        ui: IUserIO
    ):
        self.explorer = explorer
        self.file_selector = file_selector
        self.file_ops = file_ops
        self.ui = ui

    def copy_files(self, destination: str) -> None:
        try:
            selected_files = self.file_selector.get_selected_files()
            for path in selected_files:
                if self.file_ops.exists(path):
                    self.file_ops.copy2(path, destination)
            self.ui.write(f"{len(selected_files)} file(s) copied")
            self.file_selector.clear_selection()
        except Exception as e:
            self.ui.write(f"Copy error: {e}")

    def move_files(self, destination: str) -> None:
        try:
            selected_files = self.file_selector.get_selected_files()
            for path in selected_files:
                if self.file_ops.exists(path):
                    self.file_ops.move(path, destination)
            self.ui.write(f"{len(selected_files)} file(s) moved")
            self.file_selector.clear_selection()
        except Exception as e:
            self.ui.write(f"Move error: {e}")

    def delete_files(self) -> None:
        try:
            selected_files = self.file_selector.get_selected_files()
            for path in selected_files:
                if self.file_ops.is_file(path):
                    self.file_ops.remove_file(path)
                elif self.file_ops.is_dir(path):
                    self.file_ops.remove_dir_tree(path)
            self.ui.write(f"{len(selected_files)} file(s)/folder(s) deleted")
            self.file_selector.clear_selection()
        except Exception as e:
            self.ui.write(f"Delete error: {e}")


# =========================
# UI stays procedural (same idea), but uses injected UI + explorer
# =========================

def main_menu():
    selector = FileSelector()
    explorer = FileExplorer(selector)          # concrete IFileExplorer
    file_ops = LocalFileOps()                 # concrete IFileOps
    ui = ConsoleIO()                          # concrete IUserIO
    file_manager = FileManager(explorer, selector, file_ops, ui)

    while True:
        ui.write("\n--- File Explorer ---")
        ui.write("1. Display Directory")
        ui.write("2. Navigate")
        ui.write("3. Go to Parent Directory")
        ui.write("4. Select Files")
        ui.write("5. Copy")
        ui.write("6. Move")
        ui.write("7. Delete")
        ui.write("8. Quit")

        choice = ui.read("Your choice: ").strip()

        try:
            if choice == '1':
                file_manager.explorer.display_directory_contents()

            elif choice == '2':
                index = int(ui.read("Enter navigation index: "))
                file_manager.explorer.navigate(index)

            elif choice == '3':
                file_manager.explorer.go_to_parent_directory()

            elif choice == '4':
                file_manager.explorer.display_directory_contents()
                indices = ui.read("Enter file indices to select (comma-separated): ")
                selector.select_files_by_indices(indices, file_manager.explorer.current_path)

            elif choice == '5':
                dest = ui.read("Enter destination path for copying: ")
                file_manager.copy_files(dest)

            elif choice == '6':
                dest = ui.read("Enter destination path for moving: ")
                file_manager.move_files(dest)

            elif choice == '7':
                file_manager.delete_files()

            elif choice == '8':
                ui.write("Goodbye!")
                break

            else:
                ui.write("Invalid choice")

        except Exception as e:
            ui.write(f"An error occurred: {e}")


if __name__ == "__main__":
    main_menu()
