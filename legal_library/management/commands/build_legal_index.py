import shutil
from django.core.management.base import BaseCommand
from ai_module.retrieval import LegalIndexBuilder, INDEX_DIR


class Command(BaseCommand):
    help = "Build or refresh the FAISS index for legal library retrieval"

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Delete existing index before rebuilding',
        )

    def handle(self, *args, **options):
        if options['clear'] and INDEX_DIR.exists():
            shutil.rmtree(INDEX_DIR)
            self.stdout.write(self.style.WARNING("Cleared existing index directory"))

        builder = LegalIndexBuilder()
        self.stdout.write("Building FAISS legal index...")
        builder.build_index()

        stats = builder.get_index_stats()
        self.stdout.write(self.style.SUCCESS(
            f"Index built successfully:\n"
            f"  Total vectors indexed: {stats['indexed_items']}\n"
            f"  Index file size: {stats['index_file_size']} bytes\n"
            f"  Metadata file size: {stats['meta_file_size']} bytes\n"
            f"  Vectorizer file size: {stats['vectorizer_file_size']} bytes"
        ))
