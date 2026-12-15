#!/usr/bin/perl
#
# Script to generate ONVIF Technical Specifications
#
# Apache FOP to be downloaded from https://xmlgraphics.apache.org/fop/ and copied into subfolder fop.
# The FOP command can be overridden with the FOP environment variable.
#
# Cross-document references (<olink>) are resolved in two passes: first the
# targets of all referenced documents are collected into out/olink/, then the
# PDFs are generated. The script exits with 1 on unresolved olinks or FOP errors.
#
use File::Basename;
use File::Path;
use Cwd qw(abs_path);
chdir(dirname(__FILE__));
chdir('..');		# goto root folder
my $version = '2006';
my $filter;
if ($#ARGV >= 0) { $filter = $ARGV[0]; }
my $fopcmd = $ENV{'FOP'} || '/usr/local/fop-2.9/fop/fop';
my $errors = 0;

if (not $filter ) { rmtree('out'); }
mkdir 'out';

#
# Pass 1: collect the cross reference targets (section numbers etc.) of all
# documents referenced via <olink targetdoc="..."> into out/olink/<doc>.db
#
my $olinkdir = abs_path('out').'/olink';
rmtree($olinkdir);
mkdir $olinkdir;
my $olinkuri = "file://$olinkdir/";
$olinkuri =~ s|^file://([A-Za-z]:)|file:///$1|;	# Windows drive letter paths

my %targetdocs;
foreach my $xml (<doc/*.xml>) {
	open my $file, $xml or die;
	while (my $line = <$file>) {
		while ($line =~ /\btargetdoc\s*=\s*["']([^"']+)["']/g) { $targetdocs{$1} = 1; }
	}
	close $file;
}

foreach my $doc (sort keys %targetdocs) {
	if (not -e "doc/$doc.xml") {
		print "ONVIF olink error: targetdoc=\"$doc\" does not match any doc/*.xml file\n";
		$errors++;
		next;
	}
	print "\nCollecting olink targets of $doc\n";
	open my $fop, '-|', "$fopcmd -c build/fop.xconf -xml doc/$doc.xml -xsl build/xsl/onvif-fo.xsl -param collect.xref.targets only -param targets.filename \"$olinkdir/$doc.db\" -foout \"$olinkdir/$doc.fo\" 2>&1" or die $!;
	while (my $line = <$fop>) {
		if (not ($line=~/(processEvent)|(^INFO)|(org.apache.fop.apps.FopConfParser configure)|(checkTTC)|(getTTCnames)|(^Writing )/)) {
			print $line;
		}
	}
	close $fop;
	unlink "$olinkdir/$doc.fo";
	if ($? != 0 or not -e "$olinkdir/$doc.db") {
		print "ONVIF olink error: failed to collect the olink targets of $doc\n";
		$errors++;
	}
}

open my $index, '>', "out/index.html";
print $index "<html><body><ul>\n";

sub toPdf
{
	my ($name, $outname) = @_;
#
#
	my $xversion;
	open my $file, "doc/$name.xml" or die;
	while (my $line = <$file>) {
		if ($line =~ /<releaseinfo>(\d\d).(\d\d)<\/releaseinfo>/) {
			$xversion = $1.$2;
#			print "$filter => $name, $xversion $folder\n";
			last;
		}
		# old style 2.x version numbers
		if ($line =~ /<releaseinfo>(\d).(\d+)<\/releaseinfo>/) {
			$xversion = $1.$2;
			if ($2 < 10) { $xversion = $1.$2.'0'; }
#			print "$filter => $name, $xversion $folder\n";
			last;
		}
	}
	close $file;
	if ($filter && ($xversion ne $filter && $name ne $filter)) { return; }
	my $folder = $xversion;
	print "\n\n$name\n";
	if (not -e 'out/'.$folder) { mkdir 'out/'.$folder; }
#
# Suppress INFO and event messages
#
	my $filename = "$folder/ONVIF-$outname-Spec-v$xversion.pdf";
	#open my $fop, '-|', "build/fop/fop -c build/fop.xconf -xml doc/$name.xml -xsl build/xsl/onvif-fo.xsl -pdf out/$filename 2>&1" or die $!;
	open my $fop, '-|', "$fopcmd -c build/fop.xconf -xml doc/$name.xml -xsl build/xsl/onvif-fo.xsl -param onvif.olink.dir \"$olinkuri\" -pdf out/$filename 2>&1" or die $!;
	while (my $line = <$fop>) {
		if ($line =~ /ONVIF olink error/) { $errors++; }
		if (not ($line=~/(processEvent)|(^INFO)|(org.apache.fop.apps.FopConfParser configure)|(checkTTC)|(getTTCnames)/)) {
			print $line;
		}
	}
	close $fop;
	if ($? != 0) {
		print "ERROR: FOP failed for $name\n";
		$errors++;
	}
	print $index "<li><a href='$filename'>$name</a> Version $xversion</li>\n";
	
}

my %nosrv = (
	'Core' => 1,
	'Streaming' => '1',
	'ExportFileFormat' => '1',
	'MediaSigning' => '1',
	'SecurityBaseline' => '1',
	'Uplink' => '1',
	'WebRTC' => 1,
);

my @files = <doc/*.xml>;
foreach my $file (@files) {
	$file =~ s|doc\/||;
	$file =~ s|\.xml$||;
	if ($nosrv{$file}) { toPdf($file, $file); }
	else { toPdf($file, $file.'-Service'); }
}

print $index "</ul></body></html>";
close $index;

if ($errors) {
	print "\n$errors error(s) found, see the messages above.\n";
	exit 1;
}
