"""Command line entry point of the RAG pipeline (Fire)."""
import fire
from .index.indexing import start_indexing
from .llm.LLM import LLM
from .search.searching import start_searching, start_searching_dataset
from .answer.answering import start_answering, start_answering_dataset
from .evaluation.evaluating import start_evaluating
import sys


class Rag:
    """Command line interface of the RAG pipeline.

    Each public method is a sub-command (index, search, search_dataset,
    answer, answer_dataset) exposed by Fire.
    """
    def __init__(self) -> None:
        """Create the command line interface (no state)."""
        pass

    def index(self, max_chunk_size: int = 2000) -> None:
        """Chunk, tokenize and index the vLLM sources.

        Args:
            max_chunk_size: Maximum number of characters per chunk (>= 1).

        Returns:
            None. Exits with status 1 on invalid input or interruption.
        """
        try:
            assert isinstance(max_chunk_size,
                              int), "max_chunk_size must be an Int"
            assert max_chunk_size > 0, "max_chunk_size must be at least 1"
            start_indexing(max_chunk_size)
        except AssertionError as e:
            print("Error:", e)
            sys.exit(1)
        return

    def search(self, *args: str, k: int = 5) -> None:
        """Retrieve the k most relevant chunks for one query.

        Args:
            *args: Exactly one positional argument, the query.
            k: Number of chunks to retrieve (>= 1).

        Returns:
            None. Prints the retrieved sources; exits with status 1 on error.
        """
        try:
            assert len(args) == 1, "Need one query"
            assert len(args[0].strip()) > 0, "Empty query"
            assert isinstance(k, int), "k must be an Int"
            assert k > 0, "k must be at least 1"
            query = args[0]
            llm = LLM()
            start_searching(llm, query, k)
        except AssertionError as e:
            print("Error:", e)
            sys.exit(1)
        return

    def search_dataset(self, dataset_path: str,
                       save_directory: str = "data/answers",
                       k: int = 5) -> None:
        """Retrieve chunks for every question of a dataset.

        Args:
            dataset_path: Path to the JSON dataset of questions.
            save_directory: Directory where the search results are written.
            k: Number of chunks to retrieve per question (>= 1).

        Returns:
            None. Exits with status 1 on invalid input or interruption.
        """
        try:
            assert isinstance(k, int), "k must be an Int"
            assert k > 0, "k must be at least 1"
            start_searching_dataset(dataset_path, save_directory, k)
        except AssertionError as e:
            print("Error:", e)
            sys.exit(1)
        return

    def answer(self, *args: str, k: int = 5) -> None:
        """Retrieve chunks for one query and answer it with the LLM.

        Args:
            *args: Exactly one positional argument, the query.
            k: Number of chunks used as context (>= 1).

        Returns:
            None. Prints the answer; exits with status 1 on error.
        """
        try:
            assert len(args) == 1, "Need one query"
            assert isinstance(k, int), "k must be an Int"
            assert k > 0, "k must be at least 1"
            query = args[0]
            llm = LLM()
            search_result = start_searching(llm, query, k)
            start_answering(llm, query, search_result)
        except AssertionError as e:
            print(e)
            sys.exit(1)
        return

    def answer_dataset(self, student_search_results_path: str,
                       save_directory: str) -> None:
        """Answer every question of a saved search-results file.

        Args:
            student_search_results_path: Path to the JSON file produced by
                search_dataset.
            save_directory: Directory where the answers are written.

        Returns:
            None. Exits with status 1 on invalid input or interruption.
        """
        try:
            assert student_search_results_path, \
                "student_search_results_path is empty"
            assert len(save_directory) > 0, "save_directory is empty"
            start_answering_dataset(
                student_search_results_path, save_directory)
        except AssertionError as e:
            print(e)
            sys.exit(1)

    def evaluate(self, student_search_results_path: str,
                 dataset_path: str) -> None:
        """Compute the recall score of a saved search-results file.

        A question counts as found when a retrieved source comes from the
        expected file and covers enough of the expected source.

        Args:
            student_search_results_path: File written by search_dataset.
            dataset_path: Matching answered-questions dataset file.
        """
        start_evaluating(student_search_results_path, dataset_path)


def main() -> None:
    """Run the Fire command line interface.

    Returns:
        None.
    """
    try:
        fire.Fire(Rag)
    except KeyboardInterrupt:
        print("Program interrupted")
        sys.exit(1)
    except Exception as e:
        print("Error caught:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
