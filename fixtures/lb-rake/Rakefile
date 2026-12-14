require "rake/testtask"
Rake::TestTask.new(:test) do |t|
  t.libs << "lib"
  t.test_files = FileList["test/calc_test.rb"]
end
Rake::TestTask.new(:err) do |t|
  t.libs << "lib"
  t.test_files = FileList["test/err_test.rb"]
end
Rake::TestTask.new(:good) do |t|
  t.libs << "lib"
  t.test_files = FileList["test/calc_test.rb"]
  t.options = "-n test_add"
end
task default: :good
