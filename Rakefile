require "rake/testtask"
Rake::TestTask.new(:test) do |t|
  t.libs << "lib"
  t.test_files = FileList["test/*_test.rb"]
end
task :boom do
  raise "RAKE_BOOM"
end
task :ok do
  puts "DIFF::rake.ok=1"
end
task default: :ok
